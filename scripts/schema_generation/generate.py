"""Generate explicit Pydantic models for native slicer contracts."""

import argparse
import ast
import json
import keyword
import re
import shlex
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, TypeAdapter

__all__ = [
    "FieldDefinition",
    "NativeOption",
    "build_cpp_probe",
    "cpp_models",
    "cpp_outputs",
    "cpp_type",
    "main",
    "read_cpp_settings",
    "render_model",
    "run",
    "rust_default",
    "rust_models",
    "rust_type",
    "write_models",
]

ROOT = Path(__file__).resolve().parents[2]
type NativeKind = Literal[
    "float",
    "int",
    "str",
    "percent",
    "float_or_percent",
    "point2",
    "point3",
    "point2_group",
    "int_group",
    "bool",
    "enum",
]
SCALARS = {
    "float": "float",
    "int": "int",
    "str": "str",
    "percent": "float",
    "float_or_percent": "float | Annotated[str, Field(pattern=r'^[-+]?(?:\\d+(?:\\.\\d*)?|\\.\\d+)(?:[eE][-+]?\\d+)?%$')]",
    "point2": "Annotated[tuple[float, float], Field(strict=False)]",
    "point3": "Annotated[tuple[float, float, float], Field(strict=False)]",
    "point2_group": "list[Annotated[tuple[float, float], Field(strict=False)]]",
    "int_group": "list[int]",
    "bool": "bool",
    "enum": "str",
}
HEADER = """# Generated from native definitions. Regenerate instead of editing.
from pathlib import Path
from typing import Annotated, Any, Literal
from pydantic import AliasChoices, ConfigDict, Field, model_validator
from pysl1c3r.core import BasePrusaSlicerOptions, BaseOrcaSlicerOptions, BaseSliceSettings, BaseSlicerResult

"""


class NativeOption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: NativeKind
    vector: bool
    nullable: bool
    has_default: bool
    default: JsonValue = None
    default_kind: NativeKind | None = None
    default_vector: bool = False
    minimum: int | float | None = None
    maximum: int | float | None = None
    enum: list[str] = Field(default_factory=list)
    description: str = ""


@dataclass
class FieldDefinition:
    name: str
    annotation: str
    default: str | None = None
    aliases: tuple[str, ...] = ()
    description: str = ""


def run(command: Sequence[str | Path], cwd: Path) -> str:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(
            f"{shlex.join(map(str, command))}\n{result.stderr[-6000:]}"
        )
    return result.stdout


def build_cpp_probe(
    source: Path, build: Path, work: Path, engine: str, cpp_source: Path
) -> Path:
    cache = (build / "CMakeCache.txt").read_text()
    configured = re.search(
        r"^SLICER_ENGINE_SOURCE:[^=]+=(.+)$", cache, re.MULTILINE
    )
    if configured is None or Path(configured[1]).resolve() != source:
        raise ValueError("Build directory belongs to another source checkout")
    target = "prusa" if engine == "prusaslicer" else "orca"
    commands = run(["ninja", "-t", "commands", target], build).splitlines()
    arguments = iter(
        shlex.split(
            next(c for c in commands if "/PrintConfig.cpp" in c and " -c " in c)
        )
    )
    compile_args: list[str] = []
    for argument in arguments:
        if argument in ("-MF", "-MT", "-MQ"):
            next(arguments)
        elif argument not in ("-MD", "-MMD"):
            compile_args.append(argument)
    if engine == "prusaslicer":
        compile_args.append("-DPRUSA")
    compile_args[compile_args.index("-o") + 1] = str(work / "schema.o")
    compile_args[compile_args.index("-c") + 1] = str(cpp_source)
    run(compile_args, build)
    link = shlex.split(commands[-1].removeprefix(": && ").removesuffix(" && :"))
    if "&&" in link:
        link = link[: link.index("&&")]
    link = [
        arg
        for index, arg in enumerate(link)
        if not arg.endswith(".o")
        and arg
        not in (
            "-shared",
            "-bundle",
            "-undefined",
            "dynamic_lookup",
            "-Wl,-undefined,dynamic_lookup",
        )
        and not arg.startswith(
            ("-Wl,--version-script=", "-Wl,-exported_symbols_list,")
        )
        and not (
            arg == "-Xlinker"
            and index + 1 < len(link)
            and link[index + 1] in ("-undefined", "dynamic_lookup")
        )
    ]
    link[link.index("-o") + 1] = str(work / "schema")
    link.insert(1, str(work / "schema.o"))
    run(link, build)
    return work / "schema"


def read_cpp_settings(
    source: Path, build: Path, work: Path, engine: str
) -> dict[str, NativeOption]:
    executable = build_cpp_probe(
        source, build, work, engine, ROOT / "src/native/core/schema.cpp"
    )
    payloads = [
        line.removeprefix("SLICER_SCHEMA=")
        for line in run([executable], build).splitlines()
        if line.startswith("SLICER_SCHEMA=")
    ]
    if len(payloads) != 1:
        raise ValueError("Expected exactly one native configuration registry")
    return TypeAdapter(dict[str, NativeOption]).validate_json(payloads[0])


def render_model(name: str, fields: list[FieldDefinition], base: str) -> str:
    lines = [
        f"class {name}({base}):",
        "    model_config = ConfigDict(extra='forbid', populate_by_name=True, validate_default=True, strict=True, allow_inf_nan=False"
        + (", from_attributes=True" if base == "BaseSlicerResult" else "")
        + ")",
    ]
    for field in fields:
        python_name = (
            field.name + "_"
            if keyword.iskeyword(field.name) or hasattr(BaseModel, field.name)
            else field.name
        )
        options = []
        if python_name != field.name:
            options += [f"serialization_alias={field.name!r}"]
        if field.aliases or python_name != field.name:
            options += [
                f"validation_alias=AliasChoices({', '.join(repr(a) for a in (field.name, *field.aliases))})"
            ]
        if field.description:
            options += [f"description={field.description!r}"]
        declaration = f"    {python_name}: {field.annotation}"
        if options or (field.default and field.default.startswith(("[", "{"))):
            declaration += f" = Field(default={field.default if field.default is not None else '...'}{', ' if options else ''}{', '.join(options)})"
        elif field.default is not None:
            declaration += f" = {field.default}"
        lines.append(declaration)
    if base != "BaseSlicerResult" or any(
        field.annotation == "str" for field in fields
    ):
        lines += [
            "",
            "    @model_validator(mode='before')",
            "    @classmethod",
            "    def validate_model_before_init(cls, data: Any) -> Any:",
            "        return data",
        ]
    return "\n".join(lines) + "\n\n"


def cpp_models(
    metadata: dict[str, NativeOption], header: str, engine: str
) -> tuple[list[str], list[str]]:
    fields: list[FieldDefinition] = []
    point_defaults = {
        ("point2", False): TypeAdapter(tuple[float, ...]),
        ("point2", True): TypeAdapter(list[tuple[float, ...]]),
        ("point3", False): TypeAdapter(tuple[float, ...]),
        ("point3", True): TypeAdapter(list[tuple[float, ...]]),
        ("point2_group", True): TypeAdapter(list[list[tuple[float, float]]]),
    }
    for name, option in sorted(metadata.items()):
        annotation = SCALARS[option.kind]
        bounds = ", ".join(
            f"{key}={value!r}"
            for key, value in (("ge", option.minimum), ("le", option.maximum))
            if value is not None
        )
        if bounds and option.kind in ("float", "int", "percent"):
            annotation = f"Annotated[{annotation}, Field({bounds})]"
        if option.kind == "enum" and option.enum:
            annotation = f"Literal[{', '.join(map(repr, option.enum))}]"
        if option.nullable:
            annotation = f"({annotation}) | None"
        if option.vector:
            annotation = f"list[{annotation}]"
        if option.has_default and option.default_vector != option.vector:
            if option.default_kind is None:
                raise ValueError(f"Missing native default type: {name}")
            alternate = SCALARS[option.default_kind]
            annotation += (
                f" | list[{alternate}]"
                if option.default_vector
                else f" | {alternate}"
            )
        default = repr(option.default) if option.has_default else "None"
        adapter = point_defaults.get(
            (option.default_kind or option.kind, option.default_vector)
        )
        if option.has_default and adapter is not None:
            default = repr(adapter.validate_python(option.default))
        # ConfigDef shortcuts without defaults are optional overrides.
        if not option.has_default or (
            option.default is None and not option.nullable
        ):
            annotation = f"({annotation}) | None"
        fields.append(
            FieldDefinition(
                name, annotation, default, description=option.description
            )
        )
    inputs = [
        render_model(
            "PrintOptions",
            fields,
            "BasePrusaSlicerOptions"
            if engine == "prusaslicer"
            else "BaseOrcaSlicerOptions",
        )
    ]
    return inputs, cpp_outputs(header)


def cpp_type(native: str, known: set[str]) -> str:
    native_types = {
        "double": "float",
        "float": "float",
        "bool": "bool",
        "std::string": "str",
        "size_t": "Annotated[int, Field(ge=0, le=18446744073709551615)]",
        "int": "Annotated[int, Field(ge=-2147483648, le=2147483647)]",
        "unsigned int": "Annotated[int, Field(ge=0, le=4294967295)]",
    }
    if native in known:
        return native
    if native in native_types:
        return native_types[native]
    for prefix, wrapper in (
        ("std::vector<", "list"),
        ("std::optional<", "optional"),
    ):
        if native.startswith(prefix) and native.endswith(">"):
            inner = cpp_type(native[len(prefix) : -1], known)
            return f"list[{inner}]" if wrapper == "list" else f"{inner} | None"
    if native.startswith("std::array<") and native.endswith(">"):
        inner, count = native[11:-1].rsplit(",", 1)
        return (
            f"tuple[{', '.join([cpp_type(inner.strip(), known)] * int(count))}]"
        )
    if native.startswith("std::pair<") and native.endswith(">"):
        first, second = native[10:-1].split(",", 1)
        return f"tuple[{cpp_type(first.strip(), known)}, {cpp_type(second.strip(), known)}]"
    raise ValueError(f"Unsupported native C++ type: {native}")


def cpp_outputs(header: str) -> list[str]:
    outputs: list[str] = []
    known = {
        name
        for name, _ in re.findall(
            r"struct\s+(\w+)\s*\{(.*?)\};", header, re.DOTALL
        )
    }
    for name, body in re.findall(
        r"struct\s+(\w+)\s*\{(.*?)\};", header, re.DOTALL
    ):
        fields = []
        for declaration in body.split(";"):
            if not declaration.strip():
                continue
            match = re.fullmatch(
                r"(unsigned int|std::(?:array|vector|optional|pair)<.*>|[\w:]+)\s+(.+)",
                declaration.strip(),
            )
            if match is None:
                raise ValueError(f"Unsupported native C++ field: {declaration}")
            native, names = match.groups()
            annotation = cpp_type(native, known)
            fields.extend(
                FieldDefinition(part.split("=")[0].strip(), annotation)
                for part in names.split(",")
            )
        outputs.append(render_model(name, fields, "BaseSlicerResult"))
    if not outputs:
        raise ValueError("No native C++ output structures found")
    return outputs


def rust_type(native: str) -> str:
    if native.startswith("Option<") and native.endswith(">"):
        return f"({rust_type(native[7:-1])}) | None"
    if native.startswith("Vec<") and native.endswith(">"):
        return f"list[{rust_type(native[4:-1])}]"
    if native in ("f32", "f64"):
        maximum = (
            3.4028234663852886e38 if native == "f32" else 1.7976931348623157e308
        )
        return f"Annotated[float, Field(ge={-maximum!r}, le={maximum!r})]"
    if native in ("u8", "u32", "usize"):
        maximum = {"u8": 255, "u32": 4294967295, "usize": 18446744073709551615}[
            native
        ]
        return f"Annotated[int, Field(ge=0, le={maximum})]"
    if native in ("String", "&'static str"):
        return "str"
    if native in ("bool", "PathBuf"):
        return "bool" if native == "bool" else "Path"
    raise ValueError(f"Unsupported native Rust field type: {native}")


def rust_default(native: str, attrs: str, text: str) -> str | None:
    function = re.search(r'\bdefault\s*=\s*"(\w+)"', attrs)
    if function:
        value = re.search(
            rf"fn {function[1]}\(\)\s*->[^{{]+\{{(.*?)\}}", text, re.DOTALL
        )
        if value is None:
            raise ValueError(f"Missing Rust default function: {function[1]}")
        literal = (
            value[1]
            .strip()
            .removesuffix(".to_string()")
            .removesuffix(".to_owned()")
        )
        return repr(json.loads(literal))
    if native.startswith("Option<"):
        return "None"
    if re.search(r"\bdefault\b", attrs):
        return repr(
            {
                "bool": False,
                "f32": 0.0,
                "f64": 0.0,
                "u8": 0,
                "u32": 0,
                "usize": 0,
                "String": "",
            }[native]
        )
    return None


def rust_models(source: Path) -> tuple[list[str], list[str]]:
    inputs: list[str] = []
    outputs: list[str] = []
    definitions = [
        (source / "sla/supports.rs", "Settings", inputs),
        (
            source / "core/dragonfruit-slicing-engine/src/types.rs",
            "SliceJobV3",
            inputs,
        ),
        (source / "sla/supports.rs", "Estimate", outputs),
        (source / "bindings.rs", "ModelInfo", outputs),
    ]
    for path, name, destination in definitions:
        text = path.read_text()
        body = re.search(rf"(?ms)^(?:pub )?struct {name}\s*\{{(.*?)^\}}", text)
        if body is None:
            raise ValueError(f"Native structure {name} missing from {path}")
        contents = re.sub(r"(?m)^\s*//[^\n]*", "", body[1])
        fields: list[FieldDefinition] = []
        pattern = (
            r"\s*(?:#\[serde\(([^]]*)\)\]\s*)?(?:pub\s+)?(\w+)\s*:\s*([^,\n]+),"
        )
        position = 0
        for field in re.finditer(pattern, contents):
            if contents[position : field.start()].strip():
                raise ValueError(f"Unsupported Rust declaration in {name}")
            attrs, key, native = field[1] or "", field[2], field[3].strip()
            default = (
                rust_default(native, attrs, text)
                if destination is inputs
                else None
            )
            aliases = tuple(re.findall(r'\balias\s*=\s*"([^"]+)"', attrs))
            fields.append(
                FieldDefinition(key, rust_type(native), default, aliases)
            )
            position = field.end()
        if contents[position:].strip() or not fields:
            raise ValueError(f"Incomplete native Rust structure: {name}")
        destination.append(
            render_model(
                name,
                fields,
                "BaseSliceSettings"
                if destination is inputs
                else "BaseSlicerResult",
            )
        )
    return inputs, outputs


def write_models(path: Path, models: list[str]) -> None:
    if not models:
        raise ValueError("Refusing an empty native contract")
    content = HEADER + "".join(models)
    names = [
        node.name
        for node in ast.parse(content).body
        if isinstance(node, ast.ClassDef)
    ]
    path.write_text(content + f"__all__ = {names!r}\n")
    run(
        [
            "ruff",
            "check",
            "--config",
            str(ROOT / "pyproject.toml"),
            "--select",
            "F401,I,RUF022",
            "--fix",
            str(path),
        ],
        ROOT,
    )
    run(
        ["ruff", "format", "--config", str(ROOT / "pyproject.toml"), str(path)],
        ROOT,
    )


def main(engine: str) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--build-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    if engine != "dragonfruit" and args.build_dir is None:
        parser.error(
            "--build-dir must point to the built native Prusa/Orca Ninja tree"
        )
    with tempfile.TemporaryDirectory(prefix="native-schemas-") as temporary:
        work = Path(temporary)
        if engine == "dragonfruit":
            inputs, outputs = rust_models(source)
        else:
            metadata = read_cpp_settings(
                source, args.build_dir.resolve(strict=True), work, engine
            )
            header = ROOT / "src/native/api.hpp"
            inputs, outputs = cpp_models(metadata, header.read_text(), engine)
        write_models(work / "input.py", inputs)
        write_models(work / "output.py", outputs)
        args.output.mkdir(parents=True, exist_ok=True)
        for name in ("input.py", "output.py"):
            (args.output / name).write_bytes((work / name).read_bytes())
    sys.stdout.write(
        f"{engine}: {len(inputs)} input models, {len(outputs)} output models\n"
    )

"""Generate the Pydantic option models from the registry.

Flat models, because that is how a slicer's key space is actually organised:
a preset is a flat map and the upstream ``category`` metadata is absent for
roughly a third of the options, so grouping by it would be arbitrary. What each
model covers is the dialect's business -- Orca splits by preset file,
PrusaSlicer by printer technology.
"""

import keyword
import re
import textwrap

from .annotations import CUSTOM_TYPES
from .dialects.base import Dialect, ModelSpec
from .registry import ConfigOption, Registry

__all__ = [
    "collect_enum_types",
    "render_enum_types",
    "render_module",
]


def _camel(key: str) -> str:
    return "".join(part.title() for part in key.split("_"))


def enum_type_name(stem: str, prefix: str) -> str:
    """``SeamPosition`` -> ``<prefix>SeamPositionType``, without stuttering."""
    suffix = "" if stem.endswith("Type") else "Type"
    return f"{prefix}{stem}{suffix}"


def collect_enum_types(
    registry: Registry, dialect: Dialect
) -> tuple[dict[str, tuple[str, ...]], dict[str, str]]:
    """Return ``({alias: values}, {option key: alias})``.

    One alias per distinct set of accepted values. Options sharing an enum
    class *and* its value set share an alias named after the class; where a
    class is used with different subsets (``InfillPattern``) each subset gets
    its own alias, named after its first option, so the difference stays
    visible at the call site instead of being silently widened.
    """
    groups: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    for key, option in sorted(registry.options.items()):
        values = tuple(option.enum_values or option.enum_keys)
        if option.open_ended_values or option.value_kind != "enum":
            continue
        if not values or not option.enum_class:
            continue
        groups.setdefault((option.enum_class, values), []).append(key)

    sets_per_class: dict[str, int] = {}
    for enum_class, _ in groups:
        sets_per_class[enum_class] = sets_per_class.get(enum_class, 0) + 1

    aliases: dict[str, tuple[str, ...]] = {}
    by_option: dict[str, str] = {}
    for (enum_class, values), keys in groups.items():
        stem = (
            enum_class if sets_per_class[enum_class] == 1 else _camel(keys[0])
        )
        name = enum_type_name(stem, dialect.class_prefix)
        aliases[name] = values
        for key in keys:
            by_option[key] = name
    return aliases, by_option


def _annotation(
    option: ConfigOption, enum_types: dict[str, str], spec: ModelSpec
) -> str:
    if option.is_vector and spec.reads_back:
        return _reported_vector(option)
    element = _element_annotation(option, enum_types, spec)
    if not option.is_vector:
        return element
    return f"list[{_constrained_element(element, option)}]"


def _element_annotation(
    option: ConfigOption, enum_types: dict[str, str], spec: ModelSpec
) -> str:
    if _is_colour(option):
        return "ColorType"
    if option.value_kind == "enum":
        return enum_types.get(option.key, "str")
    return spec.annotations[option.value_kind]


def _is_colour(option: ConfigOption) -> bool:
    return option.value_kind == "string" and option.key.endswith(
        ("_colour", "_color")
    )


def _reported_vector(option: ConfigOption) -> str:
    """How a per-extruder option appears in the G-code config block.

    Every element is comma-joined into one comment, so numeric options split
    cleanly with ``FloatListType``; anything else may itself contain a comma
    and is kept as written rather than corrupted by splitting.
    """
    if option.value_kind in {"percent", "float_or_percent"}:
        # Each element keeps its `%`, which the plain float list cannot read.
        return "ProcentListType"
    if option.value_kind in {"float", "int"}:
        return "FloatListType"
    return "StringNoneType"


def _constrained_element(annotation: str, option: ConfigOption) -> str:
    """Attach a vector option's bounds to its elements.

    A per-extruder option is a list, so a bare ``le=`` on the field would be
    compared against the list itself rather than each value in it.
    """
    constraints = _constraints(option)
    if not constraints:
        return annotation
    return f"Annotated[{annotation}, Field({', '.join(constraints)})]"


def _constraints(option: ConfigOption) -> list[str]:
    """Field constraints Pydantic can express directly.

    Only plain numeric kinds get ``ge``/``le``: for percent and
    float-or-percent the bound applies to the numeric part of a union, which is
    checked by the shared registry validator instead.
    """
    if option.value_kind not in {"float", "int"}:
        return []
    parts: list[str] = []
    if option.min is not None:
        parts.append(f"ge={_number(option.min)}")
    if option.max is not None:
        parts.append(f"le={_number(option.max)}")
    return parts


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def _description(option: ConfigOption, display_name: str) -> str:
    """Upstream's own words for the option, plus what it leaves unsaid.

    Kept on the field rather than in a comment so it reaches
    ``model_json_schema()`` and ``help()`` like any other Pydantic metadata.
    """
    described = [option.label or option.full_label or option.key]
    if option.sidetext:
        described.append(f"[{option.sidetext}]")
    if option.tooltip:
        described += ["-", option.tooltip]
    described.append(f"({display_name} default: {_short(option.default)}")
    if option.ratio_over:
        described.append(f", % of {option.ratio_over}")
    if _percent_bounds(option):
        described.append(f", range {_percent_bounds(option)}")
    described.append(")")

    text = re.sub(r"\s+", " ", " ".join(described)).strip()
    return text.replace(" ,", ",").replace("( ", "(").replace(" )", ")")


def _short(default: object) -> str:
    text = repr(default)
    return text if len(text) <= 60 else text[:57] + "..."


def _percent_bounds(option: ConfigOption) -> str:
    """Bounds a percent field cannot express as ``ge``/``le``.

    A ``coPercent`` accepts ``"20%"``, so its ``min``/``max`` constrain the
    number inside the string; only the registry validator can enforce them.
    """
    unbounded = option.min is None and option.max is None
    if option.value_kind not in {"percent", "float_or_percent"} or unbounded:
        return ""
    return f"[{option.min}, {option.max}]"


def _render_field(
    option: ConfigOption,
    enum_types: dict[str, str],
    spec: ModelSpec,
    dialect: Dialect,
) -> str:
    if keyword.iskeyword(option.key):  # pragma: no cover - cheap guard
        raise ValueError(f"option {option.key!r} collides with a keyword")
    annotation = _annotation(option, enum_types, spec)
    arguments = ["default=None"]
    if not spec.reads_back:
        if option.is_vector:
            arguments.append("min_length=1")
        else:
            arguments.extend(_constraints(option))
    arguments.append(
        f"description={_description(option, dialect.display_name)!r}"
    )
    return (
        f"    {option.key}: {annotation} | None = Field(\n"
        f"        {',\n        '.join(arguments)},\n"
        f"    )\n"
    )


def render_module(spec: ModelSpec, registry: Registry, dialect: Dialect) -> str:
    """Render one generated module as source text."""
    options = sorted(
        (option for option in registry.options.values() if spec.covers(option)),
        key=lambda option: option.key,
    )
    _, enum_types = collect_enum_types(registry, dialect)
    fields = "\n".join(
        _render_field(option, enum_types, spec, dialect) for option in options
    )

    header = [
        '"""',
        f"{spec.title} for {dialect.display_name} {registry.version}.",
        "",
        f"Generated by ``tools/slicer_config_def`` from the "
        f"{dialect.display_name} sources at",
        f"``{registry.tag}`` ({registry.commit[:12]}). Do not edit by hand:",
        "run the generator again after changing the pinned version.",
    ]
    if spec.notes:
        header += ["", *textwrap.wrap(spec.notes, width=74)]
    header += ['"""', ""]

    if "Annotated[" in fields:
        header += ["from typing import Annotated", ""]
    header += ["from pydantic import Field", ""]
    header += [
        "from slicer_engine.core import (",
        *(f"    {name}," for name in _imported_names(spec, fields, enum_types)),
        ")",
        "",
        f'__all__ = ["{spec.class_name}"]',
        "",
        "",
        f"class {spec.class_name}({spec.base_class}):",
        f'    """{len(options)} options, straight from the '
        f'{dialect.display_name} sources."""',
        "",
    ]
    return "\n".join(header) + "\n" + fields


def _imported_names(
    spec: ModelSpec, fields: str, enum_types: dict[str, str]
) -> list[str]:
    referenced = {
        name
        for name in {*CUSTOM_TYPES, *enum_types.values()}
        if re.search(rf"\b{name}\b", fields)
    }
    return sorted({spec.base_class, *referenced})


def render_enum_types(registry: Registry, dialect: Dialect) -> str:
    """Render the shared value types for every enum option."""
    aliases, _ = collect_enum_types(registry, dialect)

    lines = [
        '"""',
        f"Accepted values of every {dialect.display_name} "
        f"{registry.version} enum option.",
        "",
        f"Generated by ``tools/slicer_config_def`` from the "
        f"{dialect.display_name} sources at",
        f"``{registry.tag}`` ({registry.commit[:12]}). Do not edit by hand.",
        "",
        "Values come from ``ConfigOptionDef::enum_values``, which is the set",
        "``Slic3r::validate`` accepts -- for some options a strict subset of the",
        "deserialiser's ``enum_keys_map``.",
        '"""',
        "",
        "from typing import Literal",
        "",
        "__all__ = [",
        *(f'    "{name}",' for name in sorted(aliases)),
        "]",
        "",
    ]
    for name in sorted(aliases):
        lines += [
            "",
            f"type {name} = Literal[",
            *(f"    {value!r}," for value in aliases[name]),
            "]",
        ]
    return "\n".join(lines) + "\n"

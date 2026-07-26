"""Parse a slicer's C++ sources into option, enum and scope tables.

Upstream declares every option as a run of statements::

    def = this->add("layer_height", coFloat);
    def->label = L("Layer height");
    def->min = 0;
    def->set_default_value(new ConfigOptionFloat(0.2));

so options are recovered by splitting the file on ``this->add`` calls and
reading the ``def->`` assignments in between. The same file also holds the enum
key maps and the legacy migrations; preset scopes come from ``Preset.cpp``.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from .cpp import join_string_literals
from .dialects.base import Dialect, DialectContext, OptionEnumReader
from .registry import VECTOR_TYPES, ConfigOption, EnumTables, value_kind_of

__all__ = [
    "EnumTables",
    "LegacyRules",
    "parse_cli_errors",
    "parse_constants",
    "parse_enum_maps",
    "parse_exit_codes",
    "parse_handle_legacy",
    "parse_options",
    "parse_scopes",
    "scopes_for",
]


_MAP_BLOCK = re.compile(
    r"static\s+(?:inline\s+)?(?:const\s+)?t_config_enum_values\s+"
    r"s_keys_map_(\w+)\s*(?:=\s*)?\{(.*?)\n\s*\};",
    re.DOTALL,
)
_ENTRY = re.compile(r'\{\s*"([^"]*)"\s*,\s*([^,}]+?)\s*,?\s*\}')
_ENUM_MEMBER = re.compile(r"(?:int\s*\(\s*)?([\w:]+)\s*\)?\s*$")


def parse_enum_maps(text: str) -> tuple[EnumTables, list[str]]:
    """Return the enum tables plus parser warnings.

    Enum member expressions are resolved positionally: upstream writes either
    bare enumerators (``ipMonotonic``) or ``int(Enum::Member)``, never explicit
    values, so a member's ordinal is its declaration index unless the same
    member repeats (``WallInfillOrder`` maps two keys onto one value).
    """
    values: dict[str, dict[str, int]] = {}
    members: dict[str, dict[str, str]] = {}
    warnings: list[str] = []
    for match in _MAP_BLOCK.finditer(text):
        name = match.group(1)
        entries = _ENTRY.findall(match.group(2))
        if not entries:
            warnings.append(f"enum {name}: no entries parsed")
            continue
        member_ids: dict[str, int] = {}
        by_key: dict[str, int] = {}
        by_member: dict[str, str] = {}
        for key, raw_value in entries:
            member = _ENUM_MEMBER.search(raw_value.strip())
            if member is None:
                warnings.append(
                    f"enum {name}: cannot read value for key {key!r}"
                )
                continue
            ident = member.group(1)
            by_key[key] = member_ids.setdefault(ident, len(member_ids))
            by_member.setdefault(ident, key)
            by_member.setdefault(ident.rsplit("::", 1)[-1], key)
        values[name] = by_key
        members[name] = by_member
    return EnumTables(values=values, members=members), warnings


_ADD_CALL = re.compile(
    r"\bdef\s*=\s*this->add(?P<nullable>_nullable)?\s*\(\s*"
    r'"(?P<key>[^"]+)"\s*,\s*(?P<type>co[A-Za-z0-9]+)\s*\)\s*;'
)
_FUNCTION_END = re.compile(r"^\}", re.MULTILINE)
_FUNCTION_HEADER = re.compile(
    r"^(?:[\w:<>,\s\*&]+?\s+)?(\w+::~?\w+)\s*\([^;{]*\)\s*(?:const\s*)?\{",
    re.MULTILINE,
)
_ASSIGN = r"def->{field}\s*=\s*(?P<value>.*?);(?=\s*(?:\n|def->|$))"

_CONSTANT = re.compile(
    r"^\s*(?:static\s+)?(?:const|constexpr)\s+(?:unsigned\s+)?"
    r"(?:int|float|double|size_t)\s+(\w+)\s*=\s*([-\d.]+)f?\s*;",
    re.MULTILINE,
)
_DEFINE = re.compile(r"^\s*#define\s+(\w+)\s+\(?\s*([-\d.]+)f?\s*\)?\s*$", re.M)

_SCALAR_FIELDS = (
    "label",
    "full_label",
    "tooltip",
    "category",
    "sidetext",
    "ratio_over",
    "cli",
)
_NUMERIC_FIELDS = ("min", "max", "max_literal")


def _list_assign_pattern(field: str) -> str:
    return r"def->" + field + r"\s*=\s*\{(?P<body>[^}]*)\}\s*;"


#: ``for (const char *opt_key : { ... }) {`` -- the body is brace-matched
#: rather than pattern-matched so upstream reindentation cannot silently drop
#: the options this loop generates.
_COPY_LOOP_HEAD = re.compile(
    r"for\s*\(\s*const\s+char\s*\*\s*opt_key\s*:\s*\{(?P<keys>[^}]*)\}\s*\)\s*\{"
)
_COPY_PREFIX = re.compile(
    r'add_nullable\s*\(\s*std::string\s*\(\s*"([^"]*)"\s*\)\s*\+\s*opt_key'
)

#: ``void PrintConfigDef::init_sla_support_params(const std::string &prefix)``
#: -- a whole init function whose keys are ``prefix + "name"``, called once per
#: prefix, so none of its options appear as a string literal anywhere.
_PREFIXED_INIT = re.compile(
    r"\w+::(?P<name>\w+)\s*\(\s*const\s+std::string\s*&\s*prefix\s*\)\s*\{"
)
_PREFIXED_CALL = re.compile(
    r'(?<![\w:])(?P<name>\w+)\s*\(\s*"(?P<prefix>[^"]*)"\s*\)\s*;'
)
#: ``prefix == "branching" ? 2 : 3`` -- a default that depends on which call
#: site is being expanded, so it has to be resolved per prefix.
_PREFIX_TERNARY = re.compile(
    r'prefix\s*==\s*"(?P<literal>[^"]*)"\s*\?\s*(?P<then>[^:]+?)\s*:\s*(?P<otherwise>[^)]+)'
)
_PREFIXED_ADD = re.compile(
    r"\bdef\s*=\s*this->add(?P<nullable>_nullable)?\s*\(\s*prefix\s*\+\s*"
    r'"(?P<key>[^"]+)"\s*,\s*(?P<type>co[A-Za-z0-9]+)\s*\)\s*;'
)


def parse_constants(*texts: str) -> dict[str, float]:
    """Collect numeric C++ constants referenced by ``min``/``max``."""
    constants: dict[str, float] = {}
    for text in texts:
        for name, raw in _CONSTANT.findall(text) + _DEFINE.findall(text):
            try:
                constants[name] = float(raw)
            except ValueError:
                continue
    return constants


def _find_field(block: str, field: str) -> str | None:
    match = re.search(_ASSIGN.format(field=field), block, re.DOTALL)
    return match.group("value").strip() if match else None


def _number(expr: str, constants: dict[str, float]) -> float | None:
    """Resolve a numeric ``min``/``max`` expression, honouring constants."""
    text = expr.strip().rstrip("f")
    try:
        return float(text)
    except ValueError:
        pass
    negated = text.startswith("-")
    name = text.lstrip("-").strip()
    if name in constants:
        value = constants[name]
        return -value if negated else value
    return None


def _string_list(block: str, field: str) -> list[str]:
    match = re.search(_list_assign_pattern(field), block)
    if not match:
        return []
    return re.findall(r'"([^"]*)"', match.group("body"))


def _balanced(text: str, start: int) -> str | None:
    """Return the parenthesised run starting at ``text[start] == '('``."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i]
    return None


def _default_expression(block: str) -> str | None:
    idx = block.find("set_default_value(")
    if idx == -1:
        return None
    return _balanced(block, idx + len("set_default_value"))


def _split_top_level(body: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    in_string = False
    i = 0
    while i < len(body):
        ch = body[i]
        if in_string:
            current.append(ch)
            if ch == "\\" and i + 1 < len(body):
                current.append(body[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            current.append(ch)
        elif ch in "({[":
            depth += 1
            current.append(ch)
        elif ch in ")}]":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
        i += 1
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return parts


def _literal(expr: str, constants: dict[str, float]) -> Any:
    expr = expr.strip()
    if expr in {"true", "false"}:
        return expr == "true"
    text = join_string_literals(expr)
    if text is not None:
        return text
    number = _number(expr, constants)
    if number is not None:
        return int(number) if number.is_integer() else number
    vec = re.match(r"Vec[23]d?\s*\((.*)\)\s*$", expr)
    if vec:
        return [
            _literal(part, constants) for part in _split_top_level(vec.group(1))
        ]
    return None


def _parse_metadata_fields(
    block: str,
    constants: dict[str, float],
    assign: Callable[[str, object], None],
) -> None:
    """Read the plain ``def->field = ...`` assignments."""
    for field_name in _SCALAR_FIELDS:
        raw = _find_field(block, field_name)
        if raw is not None:
            assign(field_name, join_string_literals(raw) or raw)
    for field_name in _NUMERIC_FIELDS:
        raw = _find_field(block, field_name)
        if raw is not None:
            assign(field_name, _number(raw, constants))
    mode = _find_field(block, "mode")
    if mode:
        assign("mode", mode)
    gui_type = _find_field(block, "gui_type")
    if gui_type:
        assign("gui_type", gui_type.split("::")[-1])
    gui_flags = _find_field(block, "gui_flags")
    if gui_flags:
        assign("gui_flags", join_string_literals(gui_flags) or gui_flags)
    for flag in ("readonly", "multiline"):
        raw = _find_field(block, flag)
        if raw is not None:
            assign(flag, raw.strip() == "true")


def _parse_enum_fields(
    block: str,
    option: ConfigOption,
    enums: EnumTables,
    assigned: set[str],
    assign: Callable[[str, object], None],
    read_option_enum: OptionEnumReader,
    context: DialectContext,
) -> None:
    """Read whatever this slicer's dialect uses to declare accepted values."""
    reading = read_option_enum(block, enums, context)
    if reading is not None:
        assign("enum_class", reading.enum_class)
        assign("enum_keys", list(reading.keys))
        assign("enum_values", list(reading.values))
        assign("enum_labels", list(reading.labels))
        assign("open_ended_values", reading.open_ended)
    for field_name in ("aliases", "shortcut"):
        entries = _string_list(block, field_name)
        if entries:
            getattr(option, field_name).extend(entries)
            assigned.add(field_name)


def _balanced_braces(text: str, open_index: int) -> str:
    """The ``{...}`` block starting at ``text[open_index]``, braces excluded."""
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[open_index + 1 : index]
    return text[open_index + 1 :]


def _balanced_body(expr: str, open_index: int) -> str:
    """Text between the bracket at ``open_index`` and its match."""
    depth = 0
    for i in range(open_index, len(expr)):
        if expr[i] in "({":
            depth += 1
        elif expr[i] in ")}":
            depth -= 1
            if depth == 0:
                return expr[open_index + 1 : i]
    return ""


def _decode_enum_default(
    parts: list[str],
    enum_name: str | None,
    option: ConfigOption,
    enums: EnumTables,
) -> Any:
    """Map ``ConfigOptionEnum<T>(tMember)`` back onto its wire key."""
    members = enums.members.get(enum_name or "", {})
    decoded = [
        key
        for part in parts
        if (key := members.get(part.split("::")[-1].strip())) is not None
    ]
    if not decoded:
        return None
    return decoded if option.is_vector else decoded[0]


def _decode_float_or_percent_default(
    parts: list[str], constants: dict[str, float]
) -> Any:
    """``ConfigOptionFloatOrPercent(50, true)`` -> ``"50%"``."""
    if len(parts) < 2:
        return None
    value = _literal(parts[0], constants)
    if value is None:
        return None
    return f"{value}%" if parts[1].strip() == "true" else value


def _decode_default(
    expr: str,
    option: ConfigOption,
    enums: EnumTables,
    constants: dict[str, float],
) -> Any:
    """Decode ``new ConfigOptionX(...)`` into a plain Python value."""
    match = re.match(
        r"\s*new\s+ConfigOption(?P<name>\w+?)(?:Nullable)?\s*"
        r"(?:<\s*(?P<enum>[\w:]+)\s*>\s*)?(?P<open>[({])",
        expr,
    )
    if not match:
        return None
    parts = [
        part
        for part in _split_top_level(
            _balanced_body(expr, match.end("open") - 1)
        )
        if part
    ]

    if option.value_kind == "enum":
        return _decode_enum_default(
            parts, match.group("enum") or option.enum_class, option, enums
        )
    if option.value_kind == "float_or_percent":
        return _decode_float_or_percent_default(parts, constants)

    values = [_literal(part, constants) for part in parts]
    if option.value_kind in {"point", "point3"} and values and parts:
        if len(values) == 1 and isinstance(values[0], list):
            return values[0]
        return values
    if option.is_vector:
        return values
    return values[0] if values else None


def _parse_block(
    key: str,
    config_type: str,
    nullable: bool,
    block: str,
    enums: EnumTables,
    constants: dict[str, float],
    line: int,
    read_option_enum: OptionEnumReader,
    context: DialectContext,
) -> tuple[ConfigOption, set[str]]:
    """Parse one ``add`` block.

    Returns the option plus the names of the fields the block actually
    assigned. Callers need that set because ``ConfigDef::add`` returns the
    *existing* entry when a key is declared twice, so a redeclaration patches
    individual fields instead of replacing the definition.
    """
    option = ConfigOption(
        key=key,
        type=config_type,
        value_kind=value_kind_of(config_type),
        is_vector=config_type in VECTOR_TYPES,
        nullable=nullable,
        source_line=line,
    )
    assigned: set[str] = set()

    def assign(field_name: str, value: object) -> None:
        setattr(option, field_name, value)
        assigned.add(field_name)

    _parse_metadata_fields(block, constants, assign)
    _parse_enum_fields(
        block, option, enums, assigned, assign, read_option_enum, context
    )

    default_expr = _default_expression(block)
    if default_expr:
        assign("default_raw", " ".join(default_expr.split()))
        assign(
            "default", _decode_default(default_expr, option, enums, constants)
        )
    return option, assigned


def _merge_redeclaration(
    existing: ConfigOption, new: ConfigOption, assigned: set[str]
) -> ConfigOption:
    """Apply a redeclaration on top of an earlier definition.

    Mirrors ``ConfigDef::add``, which looks the key up in ``this->options`` and
    hands back the existing ``ConfigOptionDef``: only ``opt_key`` and ``type``
    are unconditionally rewritten, so any field the second block leaves alone
    keeps the value set by the first (e.g. ``retract_lift_above`` keeps
    ``min = 0`` from its first declaration).
    """
    existing.type = new.type
    existing.value_kind = new.value_kind
    existing.is_vector = new.is_vector
    existing.nullable = new.nullable
    existing.owner = new.owner
    existing.source_line = new.source_line
    for field_name in assigned:
        setattr(existing, field_name, getattr(new, field_name))
    return existing


def _apply_copy_loops(
    text: str,
    options: dict[str, ConfigOption],
    warnings: list[str],
    copy_loop_fields: tuple[str, ...],
) -> None:
    """Synthesise the options upstream generates in ``for`` loops.

    ``init_fff_params`` clones the extruder-level retract options into
    ``filament_*`` nullable overrides; those never appear as a literal
    ``this->add("...")`` and would otherwise be missing from the registry.
    """
    for loop in _COPY_LOOP_HEAD.finditer(text):
        body = _balanced_body(text, loop.end() - 1)
        prefix_match = _COPY_PREFIX.search(body)
        if not prefix_match:
            continue
        prefix = prefix_match.group(1)
        for source_key in re.findall(r'"([^"]+)"', loop.group("keys")):
            source = options.get(source_key)
            if source is None:
                warnings.append(
                    f"copy loop {prefix!r}: unknown source option {source_key!r}"
                )
                continue
            derived = ConfigOption(
                key=f"{prefix}{source_key}",
                type=source.type,
                value_kind=source.value_kind,
                is_vector=source.is_vector,
                nullable=True,
                derived_from=source_key,
                source_line=source.source_line,
            )
            for field_name in copy_loop_fields:
                inherited = getattr(source, field_name)
                setattr(
                    derived,
                    field_name,
                    list(inherited)
                    if isinstance(inherited, list)
                    else inherited,
                )
            options[derived.key] = derived


_AXIS_STRUCT = re.compile(
    r"struct\s+AxisDefault\s*\{(?P<fields>.*?)\};\s*"
    r"std::vector<AxisDefault>\s+axes\s*\{(?P<rows>.*?)\n\s*\};",
    re.DOTALL,
)
_AXIS_ADD = re.compile(
    r'\bdef\s*=\s*this->add\(\s*"(?P<prefix>[^"]+)"\s*\+\s*axis\.name\s*,\s*'
    r"(?P<type>co[A-Za-z0-9]+)\s*\)\s*;"
)
_AXIS_DEFAULT = re.compile(r"new\s+ConfigOption\w+\s*\(\s*axis\.(\w+)\s*\)")


def _apply_axis_loops(
    text: str,
    options: dict[str, ConfigOption],
    enums: EnumTables,
    constants: dict[str, float],
    owners: list[tuple[int, str]],
    warnings: list[str],
    read_option_enum: OptionEnumReader,
    context: DialectContext,
) -> None:
    """Expand the ``machine_max_*`` per-axis loop in ``init_fff_params``.

    Upstream builds twelve machine-limit options from a table of X/Y/Z/E axes,
    so the keys never appear as string literals and each axis carries its own
    default vector.
    """
    for loop in _AXIS_STRUCT.finditer(text):
        fields = re.findall(
            r"std::vector<double>\s+(\w+)\s*;", loop.group("fields")
        )
        rows: dict[str, dict[str, list[float]]] = {}
        for row in re.finditer(
            r'"(\w+)"\s*,((?:\s*\{[^{}]*\}\s*,?)+)', loop.group("rows")
        ):
            vectors = [
                [float(v) for v in re.findall(r"-?\d+(?:\.\d*)?", group)]
                for group in re.findall(r"\{([^{}]*)\}", row.group(2))
            ]
            rows[row.group(1)] = dict(zip(fields, vectors, strict=False))
        if not rows:
            warnings.append("axis loop: no axis rows parsed")
            continue

        # Bound the body at the loop's own closing brace. Running to the end of
        # the function instead would let the last axis option absorb `def->`
        # assignments belonging to whatever is declared after the loop.
        body_start = text.index("{", loop.end() - 1)
        body = _balanced_braces(text, body_start)
        adds = list(_AXIS_ADD.finditer(body))
        for index, add in enumerate(adds):
            stop = (
                adds[index + 1].start() if index + 1 < len(adds) else len(body)
            )
            block = body[add.end() : stop]
            template, _ = _parse_block(
                key=add.group("prefix"),
                config_type=add.group("type"),
                nullable=False,
                block=block,
                enums=enums,
                constants=constants,
                line=text.count("\n", 0, body_start + add.start()) + 1,
                read_option_enum=read_option_enum,
                context=context,
            )
            owner = _owner_at(owners, body_start + add.start())
            default_field = _AXIS_DEFAULT.search(block)
            for axis, values in rows.items():
                option = replace(template, key=f"{add.group('prefix')}{axis}")
                option.owner = owner
                option.enum_values = list(template.enum_values)
                option.enum_labels = list(template.enum_labels)
                option.enum_keys = list(template.enum_keys)
                if default_field:
                    option.default = values.get(default_field.group(1))
                    option.default_raw = (
                        f"axis.{default_field.group(1)} ({axis})"
                    )
                options[option.key] = option


def _apply_prefixed_inits(
    text: str,
    options: dict[str, ConfigOption],
    enums: EnumTables,
    constants: dict[str, float],
    warnings: list[str],
    dialect: Dialect,
    context: DialectContext,
) -> None:
    """Expand init functions that build their keys from a prefix argument.

    Each call site supplies one prefix, so the same block of ``this->add``
    statements defines a different set of options every time it is called.
    """
    prefixes: dict[str, list[str]] = {}
    for call in _PREFIXED_CALL.finditer(text):
        prefixes.setdefault(call.group("name"), []).append(call.group("prefix"))

    for match in _PREFIXED_INIT.finditer(text):
        name = match.group("name")
        if name not in prefixes:
            continue
        body_start = match.end() - 1
        body_end = _FUNCTION_END.search(text, body_start)
        body = text[body_start : body_end.start() if body_end else len(text)]
        owner = f"PrintConfigDef::{name}"

        adds = list(_PREFIXED_ADD.finditer(body))
        if not adds:
            warnings.append(f"{owner}: no prefixed options found")
        for index, add in enumerate(adds):
            stop = (
                adds[index + 1].start() if index + 1 < len(adds) else len(body)
            )
            block = body[add.end() : stop]
            for prefix in prefixes[name]:
                resolved = _resolve_prefix_ternaries(block, prefix)
                option, _ = _parse_block(
                    key=f"{prefix}{add.group('key')}",
                    config_type=add.group("type"),
                    nullable=bool(add.group("nullable")),
                    block=resolved,
                    enums=enums,
                    constants=constants,
                    line=text.count("\n", 0, body_start + add.start()) + 1,
                    read_option_enum=dialect.read_option_enum,
                    context=context,
                )
                option.owner = owner
                options[option.key] = option


def _resolve_prefix_ternaries(block: str, prefix: str) -> str:
    """Pick the branch a given prefix takes, so the default is a value."""

    def chosen(match: re.Match[str]) -> str:
        taken = prefix == match.group("literal")
        return match.group("then" if taken else "otherwise")

    return _PREFIX_TERNARY.sub(chosen, block)


def _owner_index(text: str) -> list[tuple[int, str]]:
    """Offsets of every top-level member-function definition, in order.

    Used to attribute each ``this->add`` to its declaring ``ConfigDef``: the
    CLI defs live in the same file but are *not* part of ``print_config_def``.
    """
    return [(m.start(), m.group(1)) for m in _FUNCTION_HEADER.finditer(text)]


def _owner_at(index: list[tuple[int, str]], position: int) -> str | None:
    owner: str | None = None
    for start, name in index:
        if start > position:
            break
        owner = name
    return owner


def parse_options(
    text: str,
    enums: EnumTables,
    constants: dict[str, float],
    dialect: Dialect,
    context: DialectContext | None = None,
) -> tuple[dict[str, ConfigOption], list[str]]:
    """Parse every ``this->add`` block in ``text``.

    ``text`` must already have comments and ``#if 0`` regions removed.
    Options are keyed by ``"<owner>::<key>"``-free plain key; when two
    ``ConfigDef`` classes declare the same key (e.g. ``slice`` in the CLI defs)
    the later one wins and a warning is recorded, so callers should filter by
    :attr:`ConfigOption.owner` before merging.
    """
    context = {} if context is None else context
    options: dict[str, ConfigOption] = {}
    warnings: list[str] = []
    owners = _owner_index(text)
    matches = list(_ADD_CALL.finditer(text))
    for index, match in enumerate(matches):
        start = match.end()
        stop = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )
        function_end = _FUNCTION_END.search(text, start, stop)
        if function_end:
            stop = function_end.start()
        block = text[start:stop]
        key = match.group("key")
        option, assigned = _parse_block(
            key=key,
            config_type=match.group("type"),
            nullable=bool(match.group("nullable")),
            block=block,
            enums=enums,
            constants=constants,
            line=text.count("\n", 0, match.start()) + 1,
            read_option_enum=dialect.read_option_enum,
            context=context,
        )
        option.owner = _owner_at(owners, match.start())
        existing = options.get(key)
        if existing is None:
            options[key] = option
            continue
        if existing.owner != option.owner:
            warnings.append(
                f"option {key!r} declared by both {existing.owner} "
                f"and {option.owner}; keeping {option.owner}"
            )
            options[key] = option
            continue
        options[key] = _merge_redeclaration(existing, option, assigned)
    _apply_prefixed_inits(
        text, options, enums, constants, warnings, dialect, context
    )
    _apply_axis_loops(
        text,
        options,
        enums,
        constants,
        owners,
        warnings,
        dialect.read_option_enum,
        context,
    )
    _apply_copy_loops(text, options, warnings, dialect.copy_loop_fields)
    return options, warnings


def _read_list(text: str, identifier: str) -> list[str]:
    """Read the string entries of a ``std::vector<std::string>`` literal."""
    match = re.search(rf"\b{re.escape(identifier)}\b\s*(?:=\s*)?\{{", text)
    if not match:
        return []
    depth = 0
    start = match.end() - 1
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return re.findall(r'"([^"]+)"', text[start:i])
    return []


def parse_scopes(
    sources: dict[str, str], dialect: Dialect
) -> tuple[dict[str, list[str]], list[str]]:
    """Return ``{scope: [option keys]}`` plus warnings for empty lists."""
    scopes: dict[str, list[str]] = {}
    warnings: list[str] = []
    for scope, (file_name, identifier) in dialect.scope_sources.items():
        text = sources.get(file_name)
        if text is None:
            warnings.append(f"scope {scope}: missing source {file_name}")
            continue
        keys = _read_list(text, identifier)
        if not keys:
            warnings.append(
                f"scope {scope}: {identifier} not found in {file_name}"
            )
        scopes[scope] = keys
    return scopes, warnings


def scopes_for(key: str, scopes: dict[str, list[str]]) -> list[str]:
    """All scopes a given option key belongs to."""
    return [scope for scope, keys in scopes.items() if key in keys]


_FUNCTION = re.compile(
    r"void\s+PrintConfigDef::handle_legacy\s*\([^)]*\)\s*\{(.*?)\n\}",
    re.DOTALL,
)
#: ``} else if (opt_key == "old") { opt_key = "new";``
_RENAME = re.compile(
    r'opt_key\s*==\s*"([^"]+)"\s*\)\s*\{\s*opt_key\s*=\s*"([^"]+)"\s*;'
)
#: ``opt_key == "k" && value == "old") { value = "new";``
_VALUE_REWRITE = re.compile(
    r'opt_key\s*==\s*"([^"]+)"\s*&&\s*value\s*==\s*"([^"]*)"\s*\)\s*\{'
    r'[^}]*?value\s*=\s*"([^"]*)"\s*;'
)
_IGNORE_SET = re.compile(
    r"static\s+std::set<std::string>\s+ignore\s*=\s*\{(.*?)\};", re.DOTALL
)


@dataclass
class LegacyRules:
    """Migrations the slicer applies before a config value is deserialised."""

    #: ``{old key: current key}``
    renames: dict[str, str] = field(default_factory=dict)
    #: ``{key: {old value: current value}}``
    value_rewrites: dict[str, dict[str, str]] = field(default_factory=dict)
    #: Keys accepted for compatibility and then discarded.
    ignored: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, object]:
        return {
            "renames": self.renames,
            "value_rewrites": self.value_rewrites,
            "ignored": sorted(self.ignored),
        }


def parse_handle_legacy(
    print_config_cpp: str, ignore_identifier: str | None = None
) -> tuple[LegacyRules, list[str]]:
    """Parse the migration rules out of ``handle_legacy``."""
    match = _FUNCTION.search(print_config_cpp)
    if not match:
        return LegacyRules(), ["handle_legacy: function body not found"]
    body = match.group(1)

    rules = LegacyRules(renames=dict(_RENAME.findall(body)))
    for key, old, new in _VALUE_REWRITE.findall(body):
        rules.value_rewrites.setdefault(key, {})[old] = new
    ignored_in = print_config_cpp if ignore_identifier else body
    pattern = (
        rf"std::set<std::string>\s+{re.escape(ignore_identifier)}\s*=\s*\{{(.*?)\}};"
        if ignore_identifier
        else _IGNORE_SET.pattern
    )
    ignore_block = re.search(pattern, ignored_in, re.DOTALL)
    if ignore_block:
        rules.ignored = re.findall(r'"([^"]+)"', ignore_block.group(1))

    warnings: list[str] = []
    if not rules.renames:
        warnings.append("handle_legacy: no renames parsed")
    if not rules.ignored:
        warnings.append("handle_legacy: obsolete-key set not parsed")
    return rules, warnings


_CLI_DEFINE = re.compile(r"^\s*#define\s+(CLI_\w+)\s+(-?\d+)\s*$", re.MULTILINE)
_CLI_ERRORS_BLOCK = re.compile(
    r"std::map<int,\s*std::string>\s+cli_errors\s*=\s*\{(.*?)\n\};",
    re.DOTALL,
)
_CLI_ERROR_ENTRY = re.compile(r'\{\s*(CLI_\w+)\s*,\s*"((?:[^"\\]|\\.)*)"')


def parse_exit_codes(utils_hpp: str) -> dict[str, int]:
    """Return ``{CLI_* name: negative exit code}``."""
    return {name: int(value) for name, value in _CLI_DEFINE.findall(utils_hpp)}


def parse_cli_errors(
    orca_slicer_cpp: str, exit_codes: dict[str, int]
) -> dict[int, str]:
    """Return ``{negative exit code: human message}`` from ``cli_errors``."""
    block = _CLI_ERRORS_BLOCK.search(orca_slicer_cpp)
    if not block:
        return {}
    messages: dict[int, str] = {}
    for name, message in _CLI_ERROR_ENTRY.findall(block.group(1)):
        code = exit_codes.get(name)
        if code is not None:
            messages[code] = message.replace('\\"', '"')
    return messages


def exit_status_to_code(status: int) -> int:
    """Convert an observed process exit status to the upstream ``CLI_*`` code.

    Upstream returns negative ints; the OS reports ``status & 0xFF``.
    """
    return status - 256 if status > 127 else status

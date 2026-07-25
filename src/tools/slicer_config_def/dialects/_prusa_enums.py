"""Reading PrusaSlicer's ``set_enum`` declarations.

PrusaSlicer replaced Slic3r's ``enum_values.push_back`` with a private
``ConfigOptionEnumDef`` reachable only through ``set_enum*``. At
``version_2.9.4`` ``enum_values.push_back`` appears **zero** times, so the Orca
reader finds nothing here. Five shapes are in use::

    def->set_enum<PrinterTechnology>({ "FFF", "SLA" });              # values
    def->set_enum<BrimType>({ { "no_brim", L("No brim") }, ... });    # pairs
    def->set_enum<SLAPillarConnectionMode>(                           # from the
        ConfigOptionEnum<SLAPillarConnectionMode>::get_enum_names(),  # keys map
        { L("Zig-Zag"), ... });
    def->set_enum<TiltSpeeds>(tilt_speeds_il);                        # named list
    def->set_enum_values(GUIType::select_open, { "Tough", ... });     # open

The last one is a GUI suggestion list on a ``coString``/``coInt`` option, not a
closed set -- turning it into a ``Literal`` would reject values the slicer
accepts.
"""

import re

from ..cpp import join_string_literals
from ..registry import EnumTables
from .base import EnumReading

__all__ = ["named_value_lists", "read_option_enum", "resolve_enum_clones"]

_SET_ENUM = re.compile(r"def->set_enum<\s*(?P<enum>[\w:]+)\s*>\s*\(")
_SET_ENUM_OPEN = re.compile(
    r"def->set_enum_(?P<which>values|labels)\s*\(\s*"
    r"ConfigOptionDef::GUIType::\w+\s*,\s*\{(?P<body>[^}]*)\}"
)
_GET_ENUM_NAMES = re.compile(r"ConfigOptionEnum<\s*[\w:]+\s*>::get_enum_names")
_PAIR = re.compile(r'\{\s*"([^"]*)"\s*,\s*([^}]*?)\s*\}')
_NAMED_LIST = re.compile(
    r"std::initializer_list<[^>]*>\s+(?P<name>\w+)\s*=\s*\{(?P<body>.*?)\n\s*\};",
    re.DOTALL,
)


def named_value_lists(text: str) -> dict[str, tuple[str, ...]]:
    """``{variable: values}`` for enum lists declared as a named variable."""
    return {
        match.group("name"): tuple(
            key for key, _ in _PAIR.findall(match.group("body"))
        )
        for match in _NAMED_LIST.finditer(text)
    }


def read_option_enum(
    block: str,
    enums: EnumTables,
    named_lists: dict[str, tuple[str, ...]] | None = None,
    aliases: dict[str, str] | None = None,
) -> EnumReading | None:
    """Read the accepted values one option declares."""
    open_ended = _SET_ENUM_OPEN.search(block)
    if open_ended:
        values = tuple(re.findall(r'"([^"]*)"', open_ended.group("body")))
        if open_ended.group("which") == "labels":
            return EnumReading(labels=values, open_ended=True)
        return EnumReading(values=values, labels=values, open_ended=True)

    match = _SET_ENUM.search(block)
    if match is None:
        return None

    enum_class = _resolve(match.group("enum"), aliases or {})
    arguments = _arguments(block, match.end() - 1)
    keys = tuple(enums.values.get(enum_class, {}))

    if _GET_ENUM_NAMES.search(arguments):
        # Values are the keys map ordered by enum value, which is what
        # `enum_names_from_keys_map` builds; labels are given inline.
        return EnumReading(
            enum_class=enum_class,
            keys=keys,
            values=_ordered_by_value(enums, enum_class),
            labels=tuple(_string_literals(arguments)),
        )

    named = (named_lists or {}).get(arguments.strip())
    if named is not None:
        return EnumReading(enum_class=enum_class, keys=keys, values=named)

    pairs = _PAIR.findall(arguments)
    if pairs:
        return EnumReading(
            enum_class=enum_class,
            keys=keys,
            values=tuple(key for key, _ in pairs),
            labels=tuple(
                join_string_literals(label) or "" for _, label in pairs
            ),
        )

    values = tuple(_string_literals(arguments))
    return EnumReading(
        enum_class=enum_class, keys=keys, values=values, labels=values
    )


def _resolve(name: str, aliases: dict[str, str]) -> str:
    """``sla::SupportTreeType`` -> the name its keys map is declared under."""
    return aliases.get(name, name.split("::")[-1])


def _ordered_by_value(enums: EnumTables, enum_class: str) -> tuple[str, ...]:
    """The wire keys ordered by their C++ enum value, as upstream orders them."""
    by_key = enums.values.get(enum_class, {})
    return tuple(key for key, _ in sorted(by_key.items(), key=lambda kv: kv[1]))


def _string_literals(text: str) -> list[str]:
    return re.findall(r'"([^"]*)"', text)


def _arguments(block: str, open_index: int) -> str:
    depth = 0
    for index in range(open_index, len(block)):
        if block[index] == "(":
            depth += 1
        elif block[index] == ")":
            depth -= 1
            if depth == 0:
                return block[open_index + 1 : index]
    return ""


#: ``auto def_top_fill_pattern = def = this->add("top_fill_pattern", coEnum);``
_NAMED_OPTION = re.compile(
    r'auto\s+(?P<variable>\w+)\s*=\s*def\s*=\s*this->add\(\s*"(?P<key>[^"]+)"'
)
#: ``def->enum_def = ...(def_top_fill_pattern->enum_def->clone());``
_CLONED_ENUM = re.compile(
    r"def->enum_def\s*=\s*[^;]*?(?P<variable>\w+)->enum_def->clone\(\)"
)


def resolve_enum_clones(text: str, options: dict[str, object]) -> list[str]:
    """Copy the values of options that declare their enum by cloning another.

    ``bottom_fill_pattern`` has no ``set_enum`` at all -- it clones
    ``top_fill_pattern``'s definition, so it is invisible to a reader that only
    looks at one option's own block.
    """
    sources = {
        match.group("variable"): match.group("key")
        for match in _NAMED_OPTION.finditer(text)
    }
    warnings: list[str] = []
    blocks = list(
        re.finditer(r'\bdef\s*=\s*this->add\(\s*"(?P<key>[^"]+)"', text)
    )
    for index, block in enumerate(blocks):
        stop = (
            blocks[index + 1].start() if index + 1 < len(blocks) else len(text)
        )
        clone = _CLONED_ENUM.search(text, block.end(), stop)
        if clone is None:
            continue
        target = options.get(block.group("key"))
        source = options.get(sources.get(clone.group("variable"), ""))
        if target is None or source is None:
            warnings.append(
                f"{block.group('key')}: cannot resolve cloned enum from "
                f"{clone.group('variable')!r}"
            )
            continue
        for attribute in (
            "enum_class",
            "enum_values",
            "enum_keys",
            "enum_labels",
        ):
            inherited = getattr(source, attribute)
            setattr(
                target,
                attribute,
                list(inherited) if isinstance(inherited, list) else inherited,
            )
    return warnings

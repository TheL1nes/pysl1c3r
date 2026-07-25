"""Which options belong to an FFF print, and which to an SLA one.

``PrintConfig.hpp`` spells this out exactly: ``FullPrintConfig`` and
``SLAFullPrintConfig`` are composed from member lists written as
``PRINT_CONFIG_CLASS_DEFINE`` / ``..._DERIVED_DEFINE`` macros. That composition
is what ``finalize_print_config`` applies and what ``Slic3r::validate`` iterates,
so it is the runtime truth -- better than guessing from which ``init_*``
function declared an option, since ``init_common_params`` feeds both.
"""

import re

__all__ = ["FFF_CONFIG", "SLA_CONFIG", "parse_config_classes"]

FFF_CONFIG = "FullPrintConfig"
SLA_CONFIG = "SLAFullPrintConfig"

_CLASS = re.compile(
    r"PRINT_CONFIG_CLASS_(?P<derived>DERIVED_)?DEFINE0?\s*\(\s*(?P<name>\w+)\s*,"
)
_MEMBER = re.compile(r"\(\(\s*ConfigOption\w*(?:<[^>]*>)?\s*,\s*(\w+)\s*\)\)")
#: A derived class names its bases in a parenthesised list before the members.
#: It has to be told apart from a member -- both are parenthesised -- which the
#: absence of ``ConfigOption`` does.
_PARENTS = re.compile(r"\A\s*\((?P<parents>[^()]*)\)\s*,?")


def parse_config_classes(header: str) -> dict[str, frozenset[str]]:
    """Return ``{class name: option keys}``, parents resolved transitively."""
    own: dict[str, set[str]] = {}
    parents: dict[str, list[str]] = {}
    for match in _CLASS.finditer(header):
        name = match.group("name")
        if name == "CLASS_NAME":  # the macro definitions themselves
            continue
        body = _balanced(header, header.index("(", match.start()))
        rest = body[body.index(",") + 1 :]

        inherits = _PARENTS.match(rest) if match.group("derived") else None
        if inherits and "ConfigOption" not in inherits.group("parents"):
            parents[name] = [
                parent.strip()
                for parent in inherits.group("parents").split(",")
                if parent.strip()
            ]
            rest = rest[inherits.end() :]
        else:
            parents[name] = []
        own[name] = set(_MEMBER.findall(rest))

    resolved: dict[str, frozenset[str]] = {}

    def keys_of(name: str) -> frozenset[str]:
        if name not in resolved:
            resolved[name] = frozenset(own.get(name, set())).union(
                *(keys_of(parent) for parent in parents.get(name, [])),
                frozenset(),
            )
        return resolved[name]

    return {name: keys_of(name) for name in own}


def _balanced(text: str, open_index: int) -> str:
    """The ``(...)`` run starting at ``text[open_index]``, parens excluded."""
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return text[open_index + 1 : index]
    return text[open_index + 1 :]

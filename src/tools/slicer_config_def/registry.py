"""Schema of the emitted configuration registry."""

from dataclasses import dataclass, field
from typing import Any, Literal

__all__ = [
    "VECTOR_TYPES",
    "ConfigOption",
    "EnumTables",
    "Registry",
    "ValueKind",
    "scalar_type_of",
    "value_kind_of",
]

ValueKind = Literal[
    "float",
    "int",
    "bool",
    "string",
    "percent",
    "float_or_percent",
    "enum",
    "point",
    "point3",
    "points_groups",
]

#: ``coFloats`` -> ``coFloat`` etc. Everything not listed is a scalar type.
VECTOR_TYPES: dict[str, str] = {
    "coFloats": "coFloat",
    "coInts": "coInt",
    "coStrings": "coString",
    "coPercents": "coPercent",
    "coFloatsOrPercents": "coFloatOrPercent",
    "coBools": "coBool",
    "coEnums": "coEnum",
    "coPoints": "coPoint",
    "coPointsGroups": "coPointsGroups",
}

_KIND_BY_SCALAR: dict[str, ValueKind] = {
    "coFloat": "float",
    "coInt": "int",
    "coBool": "bool",
    "coString": "string",
    "coPercent": "percent",
    "coFloatOrPercent": "float_or_percent",
    "coEnum": "enum",
    "coPoint": "point",
    "coPoint3": "point3",
    "coPointsGroups": "points_groups",
}


def scalar_type_of(config_type: str) -> str:
    """Return the scalar ``coX`` type behind a possibly-vector type."""
    return VECTOR_TYPES.get(config_type, config_type)


def value_kind_of(config_type: str) -> ValueKind:
    """Map a ``coX`` type onto the Python-facing kind of its elements."""
    scalar = scalar_type_of(config_type)
    try:
        return _KIND_BY_SCALAR[scalar]
    except KeyError as exc:  # pragma: no cover - guards upstream additions
        raise ValueError(f"unknown ConfigOptionType {config_type!r}") from exc


@dataclass(frozen=True)
class EnumTables:
    """The two lookups every caller needs for one revision."""

    #: ``{enum name: {wire key: int}}``
    values: dict[str, dict[str, int]]
    #: ``{enum name: {C++ enumerator: wire key}}`` -- used to decode defaults.
    members: dict[str, dict[str, str]]


@dataclass
class ConfigOption:
    """One entry of ``PrintConfigDef::options``.

    ``min``/``max`` are ``None`` when upstream leaves them unset, which means
    unbounded (``-FLT_MAX``/``FLT_MAX``) -- *not* zero.
    """

    key: str
    type: str
    value_kind: ValueKind
    is_vector: bool
    nullable: bool = False
    scopes: list[str] = field(default_factory=list)
    label: str | None = None
    full_label: str | None = None
    tooltip: str | None = None
    category: str | None = None
    sidetext: str | None = None
    mode: str | None = None
    gui_type: str | None = None
    gui_flags: str | None = None
    min: float | None = None
    max: float | None = None
    max_literal: float | None = None
    ratio_over: str | None = None
    #: CLI token override; ``ConfigOptionDef::nocli`` means the option cannot
    #: be set from the command line at all.
    cli: str | None = None
    readonly: bool = False
    multiline: bool = False
    enum_class: str | None = None
    #: Values the UI/help offers; what ``Slic3r::validate`` accepts.
    enum_values: list[str] = field(default_factory=list)
    #: Full deserializer map (superset of ``enum_values``).
    enum_keys: list[str] = field(default_factory=list)
    enum_labels: list[str] = field(default_factory=list)
    #: True when the values are GUI suggestions on an open option rather than
    #: a closed set, so they must not become a ``Literal``.
    open_ended_values: bool = False
    aliases: list[str] = field(default_factory=list)
    shortcut: list[str] = field(default_factory=list)
    default: Any = None
    default_raw: str | None = None
    #: Set when the option is synthesised by an upstream copy loop.
    derived_from: str | None = None
    #: The C++ function that declared it, e.g. ``PrintConfigDef::init_fff_params``.
    owner: str | None = None
    source_line: int | None = None

    def to_json(self) -> dict[str, Any]:
        """Only what the shipped library reads back.

        The presentation and provenance fields -- label, tooltip, category,
        mode, source line and friends -- are consumed while generating the
        models, where they end up in each field's ``description``. Serialising
        them again would triple the committed file for data nothing loads.
        """
        return {
            field_name: getattr(self, field_name)
            for field_name in _RUNTIME_FIELDS
        }


#: Option attributes the runtime actually consumes.
_RUNTIME_FIELDS = (
    "key",
    "type",
    "value_kind",
    "is_vector",
    "nullable",
    "scopes",
    "min",
    "max",
    "ratio_over",
    "cli",
    "enum_values",
    "enum_keys",
    "open_ended_values",
    "default",
)


@dataclass
class Registry:
    """Everything extracted from one slicer revision."""

    version: str
    tag: str
    commit: str
    options: dict[str, ConfigOption] = field(default_factory=dict)
    #: ``{enum class name: {wire key: int value}}``
    enums: dict[str, dict[str, int]] = field(default_factory=dict)
    #: Option keys per upstream key list.
    scopes: dict[str, list[str]] = field(default_factory=dict)
    #: Resolved C++ constants referenced by ``min``/``max``.
    constants: dict[str, float] = field(default_factory=dict)
    #: ``{CLI_* name: negative exit status}``
    exit_codes: dict[str, int] = field(default_factory=dict)
    #: ``{negative exit status: human message}``
    exit_code_messages: dict[int, str] = field(default_factory=dict)
    #: ``handle_legacy`` migrations: renames, value rewrites, obsolete keys.
    legacy: dict[str, Any] = field(default_factory=dict)
    #: Diagnostics for anything the parser could not resolve.
    warnings: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        """The committed artifact: what the library loads, and nothing else.

        ``enums`` and ``constants`` are dropped -- each option already carries
        its own accepted values, and the constants only existed to resolve
        ``min``/``max`` while parsing. ``warnings`` are a report about this run,
        not data.
        """
        return {
            "version": self.version,
            "tag": self.tag,
            "commit": self.commit,
            "exit_codes": self.exit_codes,
            "exit_code_messages": {
                str(status): message
                for status, message in self.exit_code_messages.items()
            },
            "legacy": self.legacy,
            "options": {
                key: option.to_json()
                for key, option in sorted(self.options.items())
            },
        }

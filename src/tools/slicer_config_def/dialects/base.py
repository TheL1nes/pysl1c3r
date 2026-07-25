"""What differs between the slicers whose configuration we extract.

OrcaSlicer is a PrusaSlicer fork, so the two `PrintConfigDef`s are recognisably
the same object -- same `this->add("key", coType)` blocks, same
`s_keys_map_<Enum>` tables, same `handle_legacy` ending. They have drifted
apart in exactly the places collected here, and nowhere else: everything not in
a `Dialect` is shared code.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..registry import ConfigOption, EnumTables

__all__ = [
    "Dialect",
    "DialectContext",
    "EnumReading",
    "ModelSpec",
    "OptionEnumReader",
]


@dataclass(frozen=True)
class EnumReading:
    """The accepted values one option declares, however it declared them."""

    #: C++ enum class the values belong to, when there is one.
    enum_class: str | None = None
    #: Wire values the deserialiser accepts.
    keys: tuple[str, ...] = ()
    #: Wire values the UI offers -- what upstream's own validation enforces.
    values: tuple[str, ...] = ()
    #: Human labels, positionally aligned with :attr:`values`.
    labels: tuple[str, ...] = ()
    #: True when these are suggestions on an open (non-enum) option, which must
    #: not become a closed ``Literal``.
    open_ended: bool = False


#: Whatever a dialect needs to read its sources beyond the text itself --
#: named value lists, type aliases, enumerator ordinals.
type DialectContext = dict[str, object]

#: Reads one option's enum declaration out of its ``this->add`` block.
#: Returns ``None`` when the option declares no enum.
type OptionEnumReader = Callable[
    [str, EnumTables, DialectContext], EnumReading | None
]


class ModelSpec(Protocol):
    """One generated Pydantic model.

    A protocol rather than a base class because what selects an option differs
    per slicer -- Orca splits by preset file, PrusaSlicer by printer
    technology -- and each dialect says so in its own vocabulary.
    """

    @property
    def module(self) -> str: ...

    @property
    def class_name(self) -> str: ...

    @property
    def base_class(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def notes(self) -> str: ...

    @property
    def annotations(self) -> dict[str, str]: ...

    #: True for a model describing what a slice reported, rather than what a
    #: caller may set -- the two directions need different annotations.
    @property
    def reads_back(self) -> bool: ...

    def covers(self, option: ConfigOption) -> bool: ...


@dataclass(frozen=True)
class Dialect:
    """Everything slicer-specific about extracting a configuration definition."""

    #: Slug used for directories and generated module names.
    name: str
    #: How the slicer calls itself, for docstrings and messages.
    display_name: str
    #: Prefix of every generated Python name, e.g. ``OrcaSlicer``.
    class_prefix: str
    #: Repository-relative sources to read, keyed by basename once read.
    source_files: tuple[str, ...]
    #: ``ConfigDef`` constructors whose options are real slicing settings.
    print_config_owners: frozenset[str]
    #: ``{scope name: (source basename, C++ vector identifier)}``.
    scope_sources: dict[str, tuple[str, str]]
    #: Keys describing how presets relate, never overridable. Orca curates
    #: them; PrusaSlicer marks them ``nocli`` in the sources.
    structural_keys: Callable[[dict[str, str]], frozenset[str]]
    #: How this slicer's options declare their accepted values.
    read_option_enum: OptionEnumReader
    #: Fields an option-cloning loop copies from its source option. Orca copies
    #: bounds and enums; PrusaSlicer copies only presentation, so copying more
    #: would invent limits upstream does not have.
    copy_loop_fields: tuple[str, ...]
    #: Models to generate.
    models: tuple[ModelSpec, ...]
    #: Where the registry JSON, the shared value types and the models are written.
    registry_dir: Path
    types_file: Path
    models_dir: Path
    #: Git revision matching the bundled AppImage.
    default_tag: str = ""
    #: ``version.inc`` variable holding the release number.
    version_variable: str = "SLIC3R_VERSION"
    #: Source basename holding the ``CLI_*`` exit codes, when the slicer has any.
    exit_codes_file: str | None = None
    #: Source basename holding the human-readable exit-code table.
    exit_messages_file: str | None = None
    #: Identifier of an obsolete-key set declared outside ``handle_legacy``.
    legacy_ignore_identifier: str | None = None
    #: Reads whatever :attr:`read_option_enum` needs beyond the option block.
    prepare: Callable[[dict[str, str]], DialectContext] = lambda _: {}
    #: Scopes computed rather than read from a key list, e.g. which printer
    #: technology's configuration an option is a member of.
    extra_scopes: Callable[[dict[str, str]], dict[str, list[str]]] = (
        lambda _: {}
    )
    #: Runs once every option is parsed, for anything that needs to look at
    #: another option -- e.g. an enum declared by cloning a sibling's.
    finalize: Callable[..., list[str]] = lambda *_: []

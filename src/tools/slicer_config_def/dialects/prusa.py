"""PrusaSlicer, at the tag matching the bundled AppImage.

Split by printer technology rather than by preset file: settings reach the
binary as ``--option value``, so there is no per-file scope gate to model.
What *is* a real constraint is ``FullPrintConfig`` vs ``SLAFullPrintConfig`` --
an option outside the one being sliced is dropped by ``finalize_print_config``.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from ..annotations import OVERRIDE_ANNOTATION, RESULT_ANNOTATION
from ..registry import ConfigOption
from ._prusa_classes import FFF_CONFIG, SLA_CONFIG, parse_config_classes
from ._prusa_enums import named_value_lists, resolve_enum_clones
from ._prusa_enums import read_option_enum as _read_enum
from .base import Dialect, DialectContext

__all__ = ["PRUSA"]

#: What upstream marks unreachable from the command line.
NOCLI = "ConfigOptionDef::nocli"
_PREFIXED_INIT = re.compile(
    r"void\s+PrintConfigDef::(?P<name>\w+)\(\s*const\s+std::string\s*&\s*prefix\s*\)"
)
_PREFIXED_CALL = re.compile(
    r'(?P<name>init_\w+)\(\s*"(?P<prefix>[^"]*)"\s*\)\s*;'
)
_USING_ALIAS = re.compile(
    r"using\s+(?P<alias>\w+)\s*=\s*(?P<target>[\w:]+)\s*;"
)
_HEADER_ENUM = re.compile(
    r"enum(?:\s+class)?\s+(?P<name>\w+)\s*(?::\s*\w[\w\s]*)?\s*\{(?P<body>[^}]*)\}",
)


def prepare(sources: dict[str, str]) -> DialectContext:
    """Everything the enum reader needs beyond one option's own block."""
    return {
        "named_lists": named_value_lists(sources["PrintConfig.cpp"]),
        "aliases": enum_aliases(sources["PrintConfig.hpp"]),
        "ordinals": enumerator_ordinals(sources["PrintConfig.hpp"]),
    }


def read_option_enum(block, enums, context):
    """Read accepted values, with the context this dialect needs."""
    return _read_enum(
        block,
        enums,
        named_lists=context.get("named_lists"),
        aliases=context.get("aliases"),
    )


def technology_scopes(sources: dict[str, str]) -> dict[str, list[str]]:
    """Membership of ``FullPrintConfig`` / ``SLAFullPrintConfig``.

    An option outside the configuration being sliced is dropped by
    ``finalize_print_config``, so this is the constraint the models split on.
    """
    classes = parse_config_classes(sources["PrintConfig.hpp"])
    return {
        name: sorted(classes.get(name, frozenset()))
        for name in (FFF_CONFIG, SLA_CONFIG)
    }


def enum_aliases(header: str) -> dict[str, str]:
    """``{SLASupportTreeType: SupportTreeType}`` for ``using`` declarations.

    ``set_enum<sla::SupportTreeType>`` has to find ``s_keys_map_SLASupportTreeType``,
    which only the alias connects.
    """
    aliases: dict[str, str] = {}
    for match in _USING_ALIAS.finditer(header):
        target = match.group("target")
        if "::" in target:
            aliases[target] = match.group("alias")
            aliases[target.split("::")[-1]] = match.group("alias")
    return aliases


def enumerator_ordinals(header: str) -> dict[str, dict[str, int]]:
    """``{enum: {enumerator: value}}`` from the header's declaration order.

    The keys-map tables are not written in enumerator order -- for
    ``GCodeFlavor`` the map lists ``gcfSmoothie`` before ``gcfMach3`` while the
    header does the reverse. Anything that means "ordered by enum value", as
    ``get_enum_names()`` does, needs the header's order, not the map's.
    """
    ordinals: dict[str, dict[str, int]] = {}
    for match in _HEADER_ENUM.finditer(header):
        members: dict[str, int] = {}
        value = 0
        for entry in match.group("body").split(","):
            name = entry.strip().split("=")[0].strip()
            if not name or not name.isidentifier():
                continue
            if "=" in entry:
                assigned = entry.split("=", 1)[1].strip()
                if assigned.lstrip("-").isdigit():
                    value = int(assigned)
            members[name] = value
            value += 1
        if members:
            ordinals[match.group("name")] = members
    return ordinals


@dataclass(frozen=True)
class TechnologyModelSpec:
    """Every option one printer technology accepts."""

    technology: str
    config_class: str
    title: str
    notes: str = ""

    @property
    def module(self) -> str:
        return f"{self.technology}_options"

    @property
    def class_name(self) -> str:
        return f"PrusaSlicer{self.technology.upper()}Options"

    @property
    def base_class(self) -> str:
        return f"BasePrusaSlicer{self.technology.upper()}Options"

    @property
    def annotations(self) -> dict[str, str]:
        return OVERRIDE_ANNOTATION

    @property
    def reads_back(self) -> bool:
        return False

    def covers(self, option: ConfigOption) -> bool:
        # A `nocli` option cannot be passed as `--option value` at all, so
        # offering it would promise something the transport cannot deliver.
        return self.config_class in option.scopes and option.cli != NOCLI


@dataclass(frozen=True)
class ResultModelSpec:
    """Every option PrusaSlicer reports back after a slice.

    FFF writes them between ``; prusaslicer_config = begin`` and ``= end``;
    SLA writes the same set into ``prusaslicer.ini`` inside the ``.sl1``.
    """

    technology: str
    config_class: str
    title: str
    notes: str = (
        "Values arrive as C++-serialised strings, and every field is optional "
        "so one renamed line cannot fail a slice that already produced output."
    )

    @property
    def module(self) -> str:
        return f"{self.technology}_result_settings"

    @property
    def class_name(self) -> str:
        return f"PrusaSlicer{self.technology.upper()}ResultSettings"

    @property
    def base_class(self) -> str:
        return "BasePrusaSlicerResultSettings"

    @property
    def annotations(self) -> dict[str, str]:
        return RESULT_ANNOTATION

    @property
    def reads_back(self) -> bool:
        return True

    def covers(self, option: ConfigOption) -> bool:
        return self.config_class in option.scopes


_RESOURCES = Path("src/slicer_engine/resources")
_PACKAGE = Path("src/slicer_engine")

PRUSA = Dialect(
    name="prusa_slicer",
    display_name="PrusaSlicer",
    class_prefix="PrusaSlicer",
    default_tag="version_2.9.4",
    source_files=(
        "src/libslic3r/PrintConfig.cpp",
        "src/libslic3r/PrintConfig.hpp",
        "src/libslic3r/Preset.cpp",
        "src/libslic3r/Config.hpp",
        "src/libslic3r/Print.cpp",
    ),
    print_config_owners=frozenset(
        {
            "PrintConfigDef::init_common_params",
            "PrintConfigDef::init_fff_params",
            "PrintConfigDef::init_sla_params",
            "PrintConfigDef::init_sla_support_params",
            "PrintConfigDef::init_sla_tilt_params",
        }
    ),
    scope_sources={
        "print": ("Preset.cpp", "s_Preset_print_options"),
        "filament": ("Preset.cpp", "s_Preset_filament_options"),
        "machine_limits": ("Preset.cpp", "s_Preset_machine_limits_options"),
        "printer": ("Preset.cpp", "s_Preset_printer_options"),
        "sla_print": ("Preset.cpp", "s_Preset_sla_print_options"),
        "sla_material": ("Preset.cpp", "s_Preset_sla_material_options"),
        "sla_tilt": ("Preset.cpp", "s_Preset_sla_tilt_options"),
        "sla_printer": ("Preset.cpp", "s_Preset_sla_printer_options"),
        "extruder": ("PrintConfig.cpp", "m_extruder_option_keys"),
        "extruder_retract": ("PrintConfig.cpp", "m_extruder_retract_keys"),
    },
    structural_keys=lambda _: frozenset(),
    read_option_enum=read_option_enum,
    prepare=prepare,
    finalize=resolve_enum_clones,
    extra_scopes=technology_scopes,
    #: PrusaSlicer's cloning loops copy presentation only. Copying bounds, as
    #: Orca's do, would invent limits upstream does not have -- ``retract_length``
    #: has ``min = 0`` while ``filament_retract_length`` is unbounded.
    copy_loop_fields=("label", "full_label", "tooltip", "sidetext"),
    models=(
        TechnologyModelSpec(
            technology="fff",
            config_class=FFF_CONFIG,
            title="FFF (filament) options",
        ),
        TechnologyModelSpec(
            technology="sla",
            config_class=SLA_CONFIG,
            title="SLA (resin) options",
            notes=(
                "PrusaSlicer does not validate an SLA configuration at all -- "
                "DynamicPrintConfig::validate() returns success for ptSLA -- so "
                "these bounds are the only check an SLA value gets."
            ),
        ),
        ResultModelSpec(
            technology="fff",
            config_class=FFF_CONFIG,
            title="Effective FFF settings reported back by a slice",
        ),
        ResultModelSpec(
            technology="sla",
            config_class=SLA_CONFIG,
            title="Effective SLA settings reported back by a slice",
        ),
    ),
    registry_dir=_RESOURCES / "prusa_config_def",
    types_file=_PACKAGE / "core/types/prusa_slicer/config_options.py",
    models_dir=_PACKAGE / "schemas/engines/prusa_slicer/options",
    legacy_ignore_identifier="PrintConfigDef_ignore",
)

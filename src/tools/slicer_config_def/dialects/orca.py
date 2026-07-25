"""OrcaSlicer, at the tag matching the bundled AppImage.

Orca kept Slic3r's original enum declaration style -- ``enum_values.push_back``
plus an ``enum_keys_map`` pointer -- which PrusaSlicer has since replaced.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from slicer_engine.core.consts.orca_slicer import (
    ORCA_SLICER_STRUCTURAL_KEYS,
)
from slicer_engine.core.types.orca_slicer.presets import (
    OrcaSlicerOptionScope,
    OrcaSlicerPresetType,
)

from ..annotations import OVERRIDE_ANNOTATION, RESULT_ANNOTATION
from ..cpp import join_string_literals
from ..registry import ConfigOption, EnumTables
from .base import Dialect, DialectContext, EnumReading

__all__ = ["ORCA"]

_ENUM_PUSH = re.compile(
    r"def->enum_(?P<which>values|labels)\.(?:push_back|emplace_back)\s*\(([^;]*?)\)\s*;"
)
#: ``enum_keys_map`` is set either through the templated accessor or, for a
#: handful of options, by taking the address of the static map directly.
_ENUM_KEYS_MAP = re.compile(
    r"ConfigOptionEnums?<\s*([\w:]+)\s*>::get_enum_values|&\s*s_keys_map_(\w+)"
)
_LIST_ASSIGN = (
    r"def->enum_(?P<which>values|labels)\s*=\s*\{(?P<body>[^}]*)\}\s*;"
)


def read_option_enum(
    block: str, enums: EnumTables, context: DialectContext | None = None
) -> EnumReading | None:
    """Read the enum an option declares, Slic3r-style."""
    keys_map = _ENUM_KEYS_MAP.search(block)
    values: list[str] = []
    labels: list[str] = []

    for which, expr in _ENUM_PUSH.findall(block):
        text = join_string_literals(expr)
        if text is not None:
            (values if which == "values" else labels).append(text)
    for match in re.finditer(_LIST_ASSIGN, block):
        entries = re.findall(r'"([^"]*)"', match.group("body"))
        (values if match.group("which") == "values" else labels).extend(entries)

    if keys_map is None and not values and not labels:
        return None
    enum_class = (
        (keys_map.group(1) or keys_map.group(2)).split("::")[-1]
        if keys_map
        else None
    )
    return EnumReading(
        enum_class=enum_class,
        keys=tuple(enums.values.get(enum_class or "", {})),
        values=tuple(values),
        labels=tuple(labels),
    )


@dataclass(frozen=True)
class OverrideModelSpec:
    """Options a caller may override in one preset type."""

    preset_type: OrcaSlicerPresetType
    title: str
    notes: str = ""

    @property
    def module(self) -> str:
        return f"{self.preset_type}_options"

    @property
    def class_name(self) -> str:
        return f"OrcaSlicer{self.preset_type.capitalize()}Options"

    @property
    def base_class(self) -> str:
        return f"BaseOrcaSlicer{self.preset_type.capitalize()}Options"

    @property
    def annotations(self) -> dict[str, str]:
        return OVERRIDE_ANNOTATION

    @property
    def reads_back(self) -> bool:
        return False

    def covers(self, option: ConfigOption) -> bool:
        return (
            bool(self.preset_type.scopes.intersection(option.scopes))
            and option.key not in ORCA_SLICER_STRUCTURAL_KEYS
        )


@dataclass(frozen=True)
class ResultModelSpec:
    """Every option OrcaSlicer reports back in the G-code config block.

    ``DoExport`` dumps the effective ``FullPrintConfig``, i.e. the same option
    set the presets are built from -- so this is generated from the registry
    rather than hand-listed, which is what previously left 91 of 540 fields
    carrying a type the sources contradict.
    """

    module: str = "slice_result_settings"
    class_name: str = "OrcaSlicerSliceResultSettings"
    base_class: str = "BaseOrcaSlicerSliceResultSettings"
    title: str = "Effective settings reported back by a slice"
    notes: str = (
        "Values arrive as C++-serialised strings, and every field is optional "
        "so one renamed G-code comment cannot fail a whole slice."
    )

    @property
    def annotations(self) -> dict[str, str]:
        return RESULT_ANNOTATION

    @property
    def reads_back(self) -> bool:
        return True

    def covers(self, option: ConfigOption) -> bool:
        return option.owner in _FFF_CONFIG_OWNERS or bool(option.derived_from)


#: ``PrintConfigDef`` sections that make up an FFF ``FullPrintConfig``.
_FFF_CONFIG_OWNERS = frozenset(
    {
        "PrintConfigDef::init_common_params",
        "PrintConfigDef::init_fff_params",
    }
)

_RESOURCES = Path("src/slicer_engine/resources")
_PACKAGE = Path("src/slicer_engine")

ORCA = Dialect(
    name="orca_slicer",
    display_name="OrcaSlicer",
    class_prefix="OrcaSlicer",
    source_files=(
        "src/libslic3r/PrintConfig.cpp",
        "src/libslic3r/PrintConfig.hpp",
        "src/libslic3r/Preset.cpp",
        "src/libslic3r/PresetBundle.cpp",
        "src/libslic3r/Config.hpp",
        "src/libslic3r/Utils.hpp",
        "src/OrcaSlicer.cpp",
    ),
    print_config_owners=frozenset(
        {
            "PrintConfigDef::init_common_params",
            "PrintConfigDef::init_fff_params",
            "PrintConfigDef::init_sla_params",
        }
    ),
    scope_sources={
        OrcaSlicerOptionScope.PRINT: ("Preset.cpp", "s_Preset_print_options"),
        OrcaSlicerOptionScope.FILAMENT: (
            "Preset.cpp",
            "s_Preset_filament_options",
        ),
        OrcaSlicerOptionScope.MACHINE_LIMITS: (
            "Preset.cpp",
            "s_Preset_machine_limits_options",
        ),
        OrcaSlicerOptionScope.PRINTER: (
            "Preset.cpp",
            "s_Preset_printer_options",
        ),
        OrcaSlicerOptionScope.SLA_PRINT: (
            "Preset.cpp",
            "s_Preset_sla_print_options",
        ),
        OrcaSlicerOptionScope.SLA_MATERIAL: (
            "Preset.cpp",
            "s_Preset_sla_material_options",
        ),
        OrcaSlicerOptionScope.SLA_PRINTER: (
            "Preset.cpp",
            "s_Preset_sla_printer_options",
        ),
        OrcaSlicerOptionScope.PROJECT: (
            "PresetBundle.cpp",
            "s_project_options",
        ),
        OrcaSlicerOptionScope.EXTRUDER: (
            "PrintConfig.cpp",
            "m_extruder_option_keys",
        ),
        OrcaSlicerOptionScope.EXTRUDER_RETRACT: (
            "PrintConfig.cpp",
            "m_extruder_retract_keys",
        ),
        OrcaSlicerOptionScope.FILAMENT_LEGACY: (
            "PrintConfig.cpp",
            "m_filament_option_keys",
        ),
        OrcaSlicerOptionScope.FILAMENT_RETRACT: (
            "PrintConfig.cpp",
            "m_filament_retract_keys",
        ),
    },
    structural_keys=lambda _: ORCA_SLICER_STRUCTURAL_KEYS,
    read_option_enum=read_option_enum,
    copy_loop_fields=(
        "label",
        "full_label",
        "tooltip",
        "sidetext",
        "min",
        "max",
        "max_literal",
        "ratio_over",
        "enum_class",
        "enum_values",
        "enum_keys",
        "enum_labels",
        "default",
        "default_raw",
    ),
    models=(
        OverrideModelSpec(
            preset_type=OrcaSlicerPresetType.PROCESS,
            title="Process (print) options",
        ),
        OverrideModelSpec(
            preset_type=OrcaSlicerPresetType.FILAMENT,
            title="Filament options",
            notes=(
                "Every option here is a per-extruder vector upstream, so "
                "values are lists even when a single filament is used."
            ),
        ),
        OverrideModelSpec(
            preset_type=OrcaSlicerPresetType.MACHINE,
            title="Machine (printer) options",
            notes=(
                "Includes the retraction and Z-hop family, which upstream "
                "keeps in PrintConfigDef::extruder_option_keys -- writing "
                "those into a process preset has no effect."
            ),
        ),
        ResultModelSpec(),
    ),
    registry_dir=_RESOURCES / "orca_config_def",
    types_file=_PACKAGE / "core/types/orca_slicer/config_options.py",
    models_dir=_PACKAGE / "schemas/engines/orca_slicer/options",
    default_tag="v2.3.1",
    version_variable="SoftFever_VERSION",
    exit_codes_file="Utils.hpp",
    exit_messages_file="OrcaSlicer.cpp",
)

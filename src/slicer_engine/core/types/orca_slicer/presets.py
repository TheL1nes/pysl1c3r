from enum import StrEnum

__all__ = ["OrcaSlicerOptionScope", "OrcaSlicerPresetType"]


class OrcaSlicerOptionScope(StrEnum):
    """A list of option keys OrcaSlicer keeps in ``Preset.cpp``.

    The names double as the scope values stored in the generated registry, so
    the extractor, the option models and the runtime all spell them once here.
    """

    PRINT = "print"
    FILAMENT = "filament"
    PRINTER = "printer"
    MACHINE_LIMITS = "machine_limits"
    EXTRUDER = "extruder"
    EXTRUDER_RETRACT = "extruder_retract"
    FILAMENT_LEGACY = "filament_legacy"
    FILAMENT_RETRACT = "filament_retract"
    PROJECT = "project"
    SLA_PRINT = "sla_print"
    SLA_MATERIAL = "sla_material"
    SLA_PRINTER = "sla_printer"


class OrcaSlicerPresetType(StrEnum):
    """A preset JSON OrcaSlicer loads, and the option scopes it carries.

    An option written into the wrong preset type is never read, so this is what
    decides where an override may go.
    """

    PROCESS = "process"
    FILAMENT = "filament"
    MACHINE = "machine"

    @property
    def scopes(self) -> frozenset[OrcaSlicerOptionScope]:
        return _SCOPES_BY_PRESET_TYPE[self]


_SCOPES_BY_PRESET_TYPE: dict[
    OrcaSlicerPresetType, frozenset[OrcaSlicerOptionScope]
] = {
    OrcaSlicerPresetType.PROCESS: frozenset({OrcaSlicerOptionScope.PRINT}),
    OrcaSlicerPresetType.FILAMENT: frozenset({OrcaSlicerOptionScope.FILAMENT}),
    OrcaSlicerPresetType.MACHINE: frozenset(
        {
            OrcaSlicerOptionScope.PRINTER,
            OrcaSlicerOptionScope.MACHINE_LIMITS,
            OrcaSlicerOptionScope.EXTRUDER,
        }
    ),
}

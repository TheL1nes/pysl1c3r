from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerFilamentOptions

__all__ = ["FilamentPropertiesOptions"]


class FilamentPropertiesOptions(BaseOrcaSlicerFilamentOptions):
    """Filament properties for OrcaSlicer filament configuration."""

    # filament_density (g/cm^3)
    filament_density: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Filament density per extruder in g/cm^3",
    )

    # filament_cost (currency/kg)
    filament_cost: list[float] | None = Field(
        default=None, min_length=1, description="Filament cost per extruder"
    )

    # filament_type
    filament_type: list[str] | None = Field(
        default=None, min_length=1, description="Filament type per extruder"
    )

    # filament_diameter (mm)
    filament_diameter: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Filament diameter per extruder in mm",
    )

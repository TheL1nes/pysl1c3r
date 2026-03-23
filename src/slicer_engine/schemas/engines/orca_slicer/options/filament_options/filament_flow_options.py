from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerFilamentOptions

__all__ = ["FilamentFlowOptions"]


class FilamentFlowOptions(BaseOrcaSlicerFilamentOptions):
    """Filament flow settings for OrcaSlicer filament configuration."""

    # filament_flow_ratio
    filament_flow_ratio: list[float] | None = Field(
        default=None, min_length=1, description="Flow ratio per extruder"
    )

    # filament_max_volumetric_speed (mm^3/s)
    filament_max_volumetric_speed: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Maximum volumetric speed per extruder in mm^3/s",
    )

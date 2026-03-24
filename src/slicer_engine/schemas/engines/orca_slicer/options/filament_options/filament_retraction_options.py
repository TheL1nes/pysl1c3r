from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerFilamentOptions

__all__ = ["FilamentRetractionOptions"]


class FilamentRetractionOptions(BaseOrcaSlicerFilamentOptions):
    """Filament retraction settings for OrcaSlicer filament configuration."""

    # filament_retraction_length (mm)
    filament_retraction_length: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Retraction length per extruder in mm",
    )

    # filament_retraction_speed (mm/s)
    filament_retraction_speed: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Retraction speed per extruder in mm/s",
    )

    # filament_z_hop (mm)
    filament_z_hop: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Z-hop height per extruder in mm",
    )

    # filament_wipe
    filament_wipe: list[bool] | None = Field(
        default=None, min_length=1, description="Enable wipe per extruder"
    )

    # filament_wipe_distance (mm)
    filament_wipe_distance: list[float] | None = Field(
        default=None,
        min_length=1,
        description="Wipe distance per extruder in mm",
    )

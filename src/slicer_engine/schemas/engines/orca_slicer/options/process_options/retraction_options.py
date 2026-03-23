from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["RetractionOptions"]


class RetractionOptions(BaseOrcaSlicerProcessOptions):
    """Retraction settings for OrcaSlicer process configuration."""

    # retraction_length (mm)
    # Length of retraction
    retraction_length: float | None = Field(
        default=None, ge=0, description="Length of retraction in mm"
    )

    # retraction_speed (mm/s)
    # Speed of retraction
    retraction_speed: int | None = Field(
        default=None, ge=1, description="Speed of retraction in mm/s"
    )

    # z_hop (mm)
    # Z-axis lift during retraction
    z_hop: float | None = Field(
        default=None, ge=0, description="Z-axis lift during retraction in mm"
    )

    # retract_when_changing_layer
    # Retract when changing layer
    retract_when_changing_layer: bool | None = Field(
        default=None, description="Retract when changing layer"
    )

    # retraction_minimum_travel (mm)
    # Minimum travel distance for retraction
    retraction_minimum_travel: float | None = Field(
        default=None,
        ge=0,
        description="Minimum travel distance for retraction in mm",
    )

    # retract_before_wipe (%)
    # Percentage of retraction before wipe
    retract_before_wipe: str | None = Field(
        default=None, description="Percentage of retraction before wipe"
    )

    # wipe (enable wipe)
    # Enable wipe before retraction
    wipe: bool | None = Field(
        default=None, description="Enable wipe before retraction"
    )

    # wipe_distance (mm)
    # Distance to wipe before retraction
    wipe_distance: float | None = Field(
        default=None,
        ge=0,
        description="Distance to wipe before retraction in mm",
    )

    # retract_lift_above (mm)
    # Only lift above this height
    retract_lift_above: float | None = Field(
        default=None, ge=0, description="Only lift above this height in mm"
    )

    # retract_lift_below (mm)
    # Only lift below this height
    retract_lift_below: float | None = Field(
        default=None, ge=0, description="Only lift below this height in mm"
    )

    # deretraction_speed (mm/s)
    # Speed of deretraction
    deretraction_speed: int | None = Field(
        default=None, ge=1, description="Speed of deretraction in mm/s"
    )

    # retract_restart_extra (mm)
    # Extra length on restart after retraction
    retract_restart_extra: float | None = Field(
        default=None,
        description="Extra length on restart after retraction in mm",
    )

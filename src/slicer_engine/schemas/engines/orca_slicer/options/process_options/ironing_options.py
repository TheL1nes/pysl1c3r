from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["IroningOptions"]

IroningType = Literal["no ironing", "top", "topmost", "solid"]
IroningPattern = Literal["concentric", "rectilinear"]


class IroningOptions(BaseOrcaSlicerProcessOptions):
    """Ironing settings for OrcaSlicer process configuration."""

    # ironing_type
    # Type of ironing to apply
    ironing_type: IroningType | None = Field(
        default=None, description="Type of ironing to apply"
    )

    # ironing_speed (mm/s)
    # Speed for ironing
    ironing_speed: int | None = Field(
        default=None, ge=1, description="Speed for ironing in mm/s"
    )

    # ironing_flow (%)
    # Flow rate for ironing as percentage string
    ironing_flow: str | None = Field(
        default=None, description="Flow rate for ironing as percentage"
    )

    # ironing_spacing (mm)
    # Spacing between ironing passes
    ironing_spacing: float | None = Field(
        default=None, gt=0, description="Spacing between ironing passes in mm"
    )

    # ironing_pattern
    # Pattern for ironing
    ironing_pattern: IroningPattern | None = Field(
        default=None, description="Pattern for ironing"
    )

    # ironing_angle (degrees)
    # Angle for ironing pattern
    ironing_angle: float | None = Field(
        default=None, ge=0, lt=360, description="Angle for ironing pattern"
    )

    # ironing_inset (mm)
    # Inset from edges for ironing
    ironing_inset: float | None = Field(
        default=None, ge=0, description="Inset from edges for ironing in mm"
    )

    # ironing_fan_speed (%)
    # Fan speed during ironing
    ironing_fan_speed: float | None = Field(
        default=None, ge=0, le=100, description="Fan speed during ironing"
    )

from pydantic import Field

from pysl1c3r.core import BaseOrcaSlicerFilamentOptions

__all__ = ["ExhaustFanOptions"]


class ExhaustFanOptions(BaseOrcaSlicerFilamentOptions):
    """Exhaust fan and air filtration settings for OrcaSlicer filament configuration."""

    # activate_air_filtration
    activate_air_filtration: bool | None = Field(
        default=None, description="Activate air filtration system"
    )

    # complete_print_exhaust_fan_speed (0-100%)
    complete_print_exhaust_fan_speed: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Exhaust fan speed after print completes (%)",
    )

    # during_print_exhaust_fan_speed (0-100%)
    during_print_exhaust_fan_speed: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Exhaust fan speed during printing (%)",
    )

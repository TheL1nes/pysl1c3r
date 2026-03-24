from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerFilamentOptions

__all__ = ["CoolingFanOptions"]


class CoolingFanOptions(BaseOrcaSlicerFilamentOptions):
    """Cooling and fan settings for OrcaSlicer filament configuration."""

    # fan_min_speed (0-100%)
    fan_min_speed: int | None = Field(
        default=None, ge=0, le=100, description="Minimum fan speed (%)"
    )

    # fan_max_speed (0-100%)
    fan_max_speed: int | None = Field(
        default=None, ge=0, le=100, description="Maximum fan speed (%)"
    )

    # fan_cooling_layer_time (seconds)
    # Layer time below which fan runs at max speed
    fan_cooling_layer_time: int | None = Field(
        default=None,
        ge=0,
        description="Layer time threshold for max fan in seconds",
    )

    # full_fan_speed_layer
    # Layer number at which fan reaches full speed
    full_fan_speed_layer: int | None = Field(
        default=None, ge=0, description="Layer at which fan reaches full speed"
    )

    # close_fan_the_first_x_layers
    # Number of first layers with fan disabled
    close_fan_the_first_x_layers: int | None = Field(
        default=None, ge=0, description="Number of first layers with fan off"
    )

    # overhang_fan_speed (0-100%)
    overhang_fan_speed: int | None = Field(
        default=None, ge=0, le=100, description="Fan speed for overhangs (%)"
    )

    # overhang_fan_threshold
    # Overhang threshold for fan activation (percentage string)
    overhang_fan_threshold: str | None = Field(
        default=None, description="Overhang threshold for fan activation"
    )

    # additional_cooling_fan_speed (0-100%)
    additional_cooling_fan_speed: int | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Additional cooling fan speed (%)",
    )

    # reduce_fan_stop_start_freq
    reduce_fan_stop_start_freq: bool | None = Field(
        default=None, description="Reduce fan stop/start frequency"
    )

    # slow_down_for_layer_cooling
    slow_down_for_layer_cooling: bool | None = Field(
        default=None, description="Slow down printing for layer cooling"
    )

    # slow_down_layer_time (seconds)
    slow_down_layer_time: int | None = Field(
        default=None,
        ge=0,
        description="Target layer time for slowdown in seconds",
    )

    # slow_down_min_speed (mm/s)
    slow_down_min_speed: float | None = Field(
        default=None, ge=0, description="Minimum speed during slowdown in mm/s"
    )

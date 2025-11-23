from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["CoolingMiscOptions"]


class CoolingMiscOptions(BasePrusaSlicerOptions):
    # --cooling
    # Enable automatic cooling logic. Default: True (1)
    cooling: bool = False

    # --cooling-perimeter-transition-distance N
    # Distance before non-slowed perimeters where speed is restored (mm). Default: 0
    cooling_perimeter_transition_distance: float | None = None

    # --cooling-slowdown-logic
    # How printer slows down when min layer time not reached; options: uniform_cooling, consistent_surface
    cooling_slowdown_logic: (
        Literal["uniform_cooling", "consistent_surface"] | None
    ) = None

    # --cooling-tube-length N
    # Cooling tube length to limit space for moves (mm). Default: 5
    cooling_tube_length: float | None = None

    # --cooling-tube-retraction N
    # Distance of center-point of cooling tube from extruder tip (mm). Default: 91.5
    cooling_tube_retraction: float | None = None

    # --enable-dynamic-fan-speeds
    # Enable dynamic fan speed control on overhangs. (default: 0)
    enable_dynamic_fan_speeds: bool = False

    # --fan-always-on
    # Keep fan always running. Useful for PLA. (default: 0)
    fan_always_on: bool = False

    # --fan-below-layer-time N
    # Minimum layer time below which fan is interpolated. (seconds, default: 60)
    fan_below_layer_time: int | None = None

    # Layer at which fan reaches full speed. 0 = ignore (default: 0)
    full_fan_speed_layer: int | None = None

    # Maximum fan speed (%, default: 100)
    max_fan_speed: float | None = None

    # --min-fan-speed
    # Minimum PWM for the fan. (%, default: 35)
    min_fan_speed: int | None = None

    # --overhang-fan-speed-0
    # Fan speed for overhang size 0%. (%, default: 0)
    overhang_fan_speed_0: int | None = None

    # --overhang-fan-speed-1
    # Fan speed for overhang size 1%. (%, default: 0)
    overhang_fan_speed_1: int | None = None

    # --overhang-fan-speed-2
    # Fan speed for overhang size 2%. (%, default: 0)
    overhang_fan_speed_2: int | None = None

    # --overhang-fan-speed-3
    # Fan speed for overhang size 3%. (%, default: 0)
    overhang_fan_speed_3: int | None = None

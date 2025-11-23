from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["TravelMiscOptions"]


class TravelMiscOptions(BasePrusaSlicerOptions):
    # --travel-acceleration N
    # Acceleration used for travel moves. Zero = disable. (mm/s², default: 0)
    travel_acceleration: float | None = Field(ge=0)

    # --travel-lift-before-obstacle
    # Detect obstacles and lift nozzle before them. (default: 0)
    travel_lift_before_obstacle: bool = Field(ge=0)

    # --travel-max-lift N
    # Maximum lift height during ramping lift. (mm, default: 0)
    travel_max_lift: float | None = Field(ge=0)

    # --travel-ramping-lift
    # Generate ramping lift instead of direct vertical lift. (default: 0)
    travel_ramping_lift: bool = False

    # --travel-short-distance-acceleration N
    # Acceleration used for short travel moves. (mm/s², default: 0)
    travel_short_distance_acceleration: float | None = Field(ge=0)

    # --travel-slope N
    # Slope of the ramp in initial travel phase. (°, default: 0)
    travel_slope: float | None = None

    # --travel-speed N
    # Speed for travel moves. (mm/s, default: 130)
    travel_speed: float | None = Field(ge=0)

    # --travel-speed-z N
    # Speed for Z-axis movements. Zero = use regular travel speed. (mm/s, default: 0)
    travel_speed_z: float | None = Field(ge=0)

from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["MachineLimitsOptions"]


class MachineLimitsOptions(BasePrusaSlicerOptions):
    # --machine-limits-usage
    # How to apply the Machine Limits. Options: emit_to_gcode, time_estimate_only, ignore; default: time_estimate_only
    machine_limits_usage: (
        Literal["emit_to_gcode", "time_estimate_only", "ignore"] | None
    ) = None

    # --machine-max-acceleration-e N
    # Maximum acceleration of the E axis (mm/s², default: 10000,5000)
    machine_max_acceleration_e: tuple[float, float] | None = None

    # --machine-max-acceleration-extruding N
    # Maximum acceleration when extruding (mm/s², default: 1500,1250)
    machine_max_acceleration_extruding: tuple[float, float] | None = None

    # --machine-max-acceleration-retracting N
    # Maximum acceleration when retracting. Not used for RepRapFirmware. (mm/s², default: 1500,1250)
    machine_max_acceleration_retracting: tuple[float, float] | None = None

    # --machine-max-acceleration-travel N
    # Maximum acceleration for travel moves. (mm/s², default: 1500,1250)
    machine_max_acceleration_travel: tuple[float, float] | None = None

    # --machine-max-acceleration-x N
    # Maximum acceleration of the X axis (mm/s², default: 9000,1000)
    machine_max_acceleration_x: tuple[float, float] | None = None

    # --machine-max-acceleration-y N
    # Maximum acceleration of the Y axis (mm/s², default: 9000,1000)
    machine_max_acceleration_y: tuple[float, float] | None = None

    # --machine-max-acceleration-z N
    # Maximum acceleration of the Z axis (mm/s², default: 500,200)
    machine_max_acceleration_z: tuple[float, float] | None = None

    # --machine-max-feedrate-e N
    # Maximum feedrate of the E axis (mm/s, default: 120,120)
    machine_max_feedrate_e: tuple[float, float] | None = None

    # --machine-max-feedrate-x N
    # Maximum feedrate of the X axis (mm/s, default: 500,200)
    machine_max_feedrate_x: tuple[float, float] | None = None

    # --machine-max-feedrate-y N
    # Maximum feedrate of the Y axis (mm/s, default: 500,200)
    machine_max_feedrate_y: tuple[float, float] | None = None

    # --machine-max-feedrate-z N
    # Maximum feedrate of the Z axis (mm/s, default: 12,12)
    machine_max_feedrate_z: tuple[float, float] | None = None

    # --machine-max-jerk-e N
    # Maximum jerk of the E axis (mm/s, default: 2.5,2.5)
    machine_max_jerk_e: tuple[float, float] | None = None

    # --machine-max-jerk-x N
    # Maximum jerk of the X axis (mm/s, default: 10,10)
    machine_max_jerk_x: tuple[float, float] | None = None

    # --machine-max-jerk-y N
    # Maximum jerk of the Y axis (mm/s, default: 10,10)
    machine_max_jerk_y: tuple[float, float] | None = None

    # --machine-max-jerk-z N
    # Maximum jerk of the Z axis (mm/s, default: 0.2,0.4)
    machine_max_jerk_z: tuple[float, float] | None = None

    # --machine-max-junction-deviation N
    # Maximum Junction Deviation (M205 J). Applies only if JD > 0 on Marlin. Used for time estimates and G-code Viewer speeds instead of Jerk. (mm, default: 0,0)
    machine_max_junction_deviation: tuple[float, float] | None = None

    # --machine-min-extruding-rate N
    # Minimum feedrate when extruding (M205 S) (mm/s, default: 0,0)
    machine_min_extruding_rate: tuple[float, float] | None = None

    # --machine-min-travel-rate N
    # Minimum travel feedrate (M205 T) (mm/s, default: 0,0)
    machine_min_travel_rate: tuple[float, float] | None = None

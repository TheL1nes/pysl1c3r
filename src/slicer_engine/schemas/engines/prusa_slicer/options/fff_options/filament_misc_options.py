from typing import Literal

from pydantic_extra_types.color import Color

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["FilamentMiscOptions"]


class FilamentMiscOptions(BasePrusaSlicerOptions):
    # --filament-abrasive
    # Marks filament as abrasive. (default: 0)
    filament_abrasive: int | None = None

    # --filament-colour ABCD
    # Visual help in UI for filament color. (default: #29B2B2)
    filament_colour: Color | None = None

    # --filament-cooling-final-speed N
    # Final speed for cooling moves. (mm/s, default: 3.4)
    filament_cooling_final_speed: float | None = None

    # --filament-cooling-initial-speed N
    # Initial speed for cooling moves. (mm/s, default: 2.2)
    filament_cooling_initial_speed: float | None = None

    # --filament-cooling-moves N
    # Number of back-and-forth cooling moves. (default: 4)
    filament_cooling_moves: int | None = None

    # --filament-cost N
    # Filament cost per kg for statistics. (default: 0)
    filament_cost: float | None = None

    # --filament-density N
    # Filament density for statistics. (g/cm³, default: 0)
    filament_density: float | None = None

    # Speed for loading filament after retraction. 0 = use retraction speed. (mm/s, default: 0)
    filament_deretract_speed: float | None = None

    # Filament diameter (mm, default: 1.75)
    filament_diameter: float | None = None

    # Max speed for infill with self-intersections. 0 = no limit. (mm/s, default: 0)
    filament_infill_max_crossing_speed: float | None = None

    # Max speed for infill without self-intersections. 0 = no limit. (mm/s, default: 0)
    filament_infill_max_speed: float | None = None

    # Time to load new filament during tool change (s, default: 0)
    filament_load_time: int | None = None

    # Speed for loading filament on wipe tower (mm/s, default: 28)
    filament_loading_speed: float | None = None

    # Speed at start of filament loading (mm/s, default: 3)
    filament_loading_speed_start: float | None = None

    # Maximum volumetric speed for this filament (mm³/s, default: 0)
    filament_max_volumetric_speed: float | None = None

    # Minimal purge volume on wipe tower after tool change (mm³, default: 15)
    filament_minimal_purge_on_wipe_tower: float | None = None

    # Perform ramming for multitool printers (default: 0 = disabled)
    filament_multitool_ramming: bool = False

    # Flow used for ramming filament before toolchange (mm³/s, default: 10)
    filament_multitool_ramming_flow: float | None = None

    # Volume to be rammed before toolchange (mm³, default: 10)
    filament_multitool_ramming_volume: float | None = None

    # Notes regarding the filament (default: "")
    filament_notes: str | None = None

    # Purge volume modifier for filament level (% of default, default: 100)
    filament_purge_multiplier: float | None = None

    # Ramming parameters string used by RammingDialog (default provided)
    filament_ramming_parameters: str | None = None

    # Retraction not triggered for travel moves shorter than this (mm, default: 2)
    filament_retract_before_travel: float | None = None

    # Quick retract before wipe movement (% of normal, default: 0)
    filament_retract_before_wipe: float | None = None

    # Enforce retraction on every Z move (default: 0 = disabled)
    filament_retract_layer_change: bool = False

    # Retraction length (mm, 0 = disabled, default: 2)
    filament_retract_length: float | None = None

    # Retraction length before toolchange (mm, 0 = disabled, default: 10)
    filament_retract_length_toolchange: float | None = None

    # Z lift height applied before travel (mm, default: 0)
    filament_retract_lift: float | None = None

    # Z lift only above this Z height (mm, default: 0)
    filament_retract_lift_above: float | None = None

    # Z lift only below this Z height (mm, default: 0)
    filament_retract_lift_below: float | None = None

    # Additional filament pushed after travel compensation (mm, default: 0)
    filament_retract_restart_extra: float | None = None

    # Additional filament pushed after retraction for toolchange (mm, default: 0)
    filament_retract_restart_extra_toolchange: float | None = None

    # Speed for retractions (mm/s, default: 40)
    filament_retract_speed: float | None = None

    # Distance between closed loop endpoints to reduce seam. 0 = disabled (mm or %, default: 15)
    filament_seam_gap_distance: float | None = None

    # Filament shrinkage compensation in XY axis (% of scale, default: 0)
    filament_shrinkage_compensation_xy: float | None = None

    # Filament shrinkage compensation in Z axis (% of scale, default: 0)
    filament_shrinkage_compensation_z: float | None = None

    # Soluble filament flag (default: 0 = False)
    filament_soluble: bool = False

    # Empty filament spool weight (g, default: 0)
    filament_spool_weight: float | None = None

    # Filament stamping movement distance (mm, default: 0)
    filament_stamping_distance: float | None = None

    # Speed used for stamping (mm/s, default: 20)
    filament_stamping_loading_speed: float | None = None

    # Delay after filament unload for tool change (s, default: 0)
    filament_toolchange_delay: int | None = None

    # Lift before obstacle detection (default: 0 = disabled)
    filament_travel_lift_before_obstacle: bool = False

    # Maximum lift height during travel (mm, default: 0)
    filament_travel_max_lift: float | None = None

    # Generate ramping lift instead of direct lift (default: 0 = disabled)
    filament_travel_ramping_lift: bool = False

    # Slope of the ramp in initial phase of travel (°, default: 0)
    filament_travel_slope: float | None = None

    # Filament type for custom G-codes
    filament_type: (
        Literal[
            "PLA",
            "PET",
            "ABS",
            "ASA",
            "FLEX",
            "HIPS",
            "EDGE",
            "NGEN",
            "PA",
            "NYLON",
            "PVA",
            "PC",
            "PP",
            "PEI",
            "PEEK",
            "PEKK",
            "POM",
            "PSU",
            "PVDF",
            "SCAFF",
        ]
        | str
        | None
    ) = None

    # Time to unload filament during tool change (s, default: 0)
    filament_unload_time: int | None = None

    # Speed for unloading filament (mm/s, default: 90)
    filament_unloading_speed: float | None = None

    # Speed used immediately after ramming during unloading (mm/s, default: 100)
    filament_unloading_speed_start: float | None = None

    # Move nozzle while retracting to minimize blobs (default: 0 = disabled)
    filament_wipe: bool = False

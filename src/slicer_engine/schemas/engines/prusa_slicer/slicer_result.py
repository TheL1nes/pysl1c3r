from datetime import timedelta
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, FilePath, Json
from pydantic_extra_types.color import Color

from slicer_engine.core import (
    BaseSlicerResult,
    PrusaSlicerFDMStatusEnum,
    convert_empty_string_to_none,
    convert_list_of_values_to_list_of_float,
    convert_procents_to_float,
    convert_ps_time_to_timedelta,
    convert_string_to_float_tuple,
)

__all__ = ["PSFDMSliceResult", "PSFDMSliceResultSettings"]


class PSFDMSliceResultSettings(BaseSlicerResult):
    # Enable G2/G3 moves in G-code. Options: disabled, emit_center; default: disabled
    arc_fitting: Literal["disabled", "emit_center"]

    # Enable/disable automatic emission of temperature commands if custom Start G-code contains them
    autoemit_temperature_commands: bool = False

    # Automatically calculates extrusion widths based on the nozzle diameter.
    automatic_extrusion_widths: bool = False

    # Automatically combines infill of several layers to speed up print while preserving thin perimeters.
    automatic_infill_combination: bool = False

    # Maximum layer height for combining infill when automatic infill combining is enabled.
    # Can be absolute in mm or percentage of nozzle diameter. (default: 100%)
    automatic_infill_combination_max_layer_height: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Avoid areas where filament may curl up; slows down print and G-code generation
    avoid_crossing_curled_overhangs: bool = False

    # Optimize travel moves to minimize perimeter crossing; slows down print and G-code generation
    avoid_crossing_perimeters: bool = False

    # Maximum detour length for avoid crossing perimeters. If longer, avoid crossing is not applied.
    # Can be absolute or percentage of direct travel path. Zero = disabled. (mm or %, default: 0)
    avoid_crossing_perimeters_max_detour: float

    # Custom bed shape; default: 0x0,200x0,200x200,0x200
    bed_shape: str

    # Bed temperature after first layer (°C). Zero disables bed temperature control. Default: 0
    bed_temperature: int

    # The extruder which determines bed temperatures. 0 = use first printing extruder for first two layers. (default: 0)
    bed_temperature_extruder: int

    # Custom G-code inserted before each layer change
    before_layer_gcode: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Custom G-code inserted between objects when sequential printing
    between_objects_gcode: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Enable binary G-code output if firmware supports it
    binary_gcode: bool = False

    # Bridging angle override. 0 = automatic calculation, 180° = zero angle. (°, default: 0)
    bridge_angle: float

    # Fan speed enforced during bridges/overhangs (%). Default: 100
    bridge_fan_speed: int

    # Factor affecting the amount of plastic for bridging. (default: 1)
    bridge_flow_ratio: float

    # Speed for printing bridges. (mm/s, default: 60)
    bridge_speed: float = Field(ge=0)

    # Offset of brim from the printed object.
    # The offset is applied after the elephant foot compensation. (mm, default: 0)
    brim_separation: float

    # The places where the brim will be printed around each object on the first layer.
    # Options: no_brim, outer_only, inner_only, outer_and_inner; default: outer_only
    brim_type: Literal["no_brim", "outer_only", "inner_only", "outer_and_inner"]

    # The horizontal width of the brim that will be printed around each object on the first layer.
    # When raft is used, no brim is generated (use raft_first_layer_expansion). (mm, default: 0)
    brim_width: float = Field(ge=0)

    # Minimal chamber temperature before print starts (°C). Zero disables. Default: 0
    chamber_minimal_temperature: int

    # Required chamber temperature for the print (°C). Zero disables. Default: 0
    chamber_temperature: int

    # G-code used for color change. Default: M600
    color_change_gcode: str

    # Heights at which filament change occurs
    colorprint_heights: Annotated[
        list[float], BeforeValidator(lambda x: x if x else list())
    ] = Field(default_factory=list)

    # Complete one object before starting next in multi-object prints
    complete_objects: bool = False

    # Enable automatic cooling logic. Default: True (1)
    cooling: bool = False

    # Distance before non-slowed perimeters where speed is restored (mm). Default: 0
    cooling_perimeter_transition_distance: float

    # How printer slows down when min layer time not reached; options: uniform_cooling, consistent_surface
    cooling_slowdown_logic: Literal["uniform_cooling", "consistent_surface"]

    # Cooling tube length to limit space for moves (mm). Default: 5
    cooling_tube_length: float

    # Distance of center-point of cooling tube from extruder tip (mm). Default: 91.5
    cooling_tube_retraction: float

    # JSON string defining extra filament parameters for custom G-code
    custom_parameters_filament: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # JSON string defining extra print parameters for custom G-code
    custom_parameters_print: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # JSON string defining extra printer parameters for custom G-code
    custom_parameters_printer: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Acceleration reset after role-specific values are used. 0 prevents resetting. (mm/s², default: 0)
    default_acceleration: float

    # Speed for loading filament after retraction. 0 uses retraction speed. (mm/s, default: 0)
    deretract_speed: float

    disable_fan_first_layers: float

    # Experimental option for preventing support material from being generated under bridged areas.
    dont_support_bridges: bool = False

    # Draft shield behavior: disabled, limited, enabled (default: disabled)
    draft_shield: Literal["disabled", "limited", "enabled"]

    # Distance for auto-arrange feature on plater. (mm, default: 6)
    duplicate_distance: float

    # Shrinks first layer in XY to compensate for Elephant Foot effect. (mm, default: 0)
    elefant_foot_compensation: float

    # Enable dynamic fan speed control on overhangs. (default: 0)
    enable_dynamic_fan_speeds: bool = False

    # Enables dynamic speed control on overhangs.
    enable_dynamic_overhang_speeds: bool = False

    # Filament-specific end G-code.
    end_filament_gcode: str

    # End G-code executed at end of print.
    end_gcode: str

    # Add solid infill near sloping surfaces to guarantee vertical shell thickness.
    # Options: disabled, partial, enabled; default: enabled
    ensure_vertical_shell_thickness: Literal["disabled", "partial", "enabled"]

    # Acceleration for external perimeters. 0 uses perimeter value. (mm/s², default: 0)
    external_perimeter_acceleration: float

    # Manual extrusion width for external perimeters. Zero = use default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    external_perimeter_extrusion_width: float

    # Speed of external perimeters (visible ones). Can be percentage of perimeters speed. Zero = auto. (mm/s or %, default: 50)
    external_perimeter_speed: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0)

    # Print contour perimeters from outermost to innermost instead of default inverse order.
    external_perimeters_first: bool = False

    # Extra distance for loading filament. Positive = longer, negative = shorter. (mm, default: -2)
    extra_loading_move: float

    # Add extra perimeters to support sloping walls until more than 70% of loop above is supported.
    extra_perimeters: bool = False

    # Detect overhangs where bridges cannot be anchored, and fill with extra perimeter paths.
    extra_perimeters_on_overhangs: bool = False

    # Vertical clearance of nozzle for collision checks. (mm, default: 20)
    extruder_clearance_height: float

    # Radius for collision checking of extruder assembly. (mm, default: 20)
    extruder_clearance_radius: float

    # Visual help in UI for extruder color. (default: "")
    extruder_colour: Annotated[
        Color | None, BeforeValidator(lambda x: x if x else None)
    ] = None

    # XY displacement of extruders for firmware without built-in offset handling. (mm, default: 0x0)
    extruder_offset: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Axis letter for extruder (usually E). (default: E)
    extrusion_axis: str

    # Flow multiplier to adjust extrusion amount. (default: 1)
    extrusion_multiplier: float

    # Manual extrusion width for general use. Zero = auto-derived from nozzle diameter. Can be percentage. (mm or %, default: 0)
    extrusion_width: float

    # Keep fan always running. Useful for PLA. (default: 0)
    fan_always_on: bool = False

    # Minimum layer time below which fan is interpolated. (seconds, default: 60)
    fan_below_layer_time: int

    # Marks filament as abrasive. (default: 0)
    filament_abrasive: int

    # Visual help in UI for filament color. (default: #29B2B2)
    filament_colour: Color

    # Final speed for cooling moves. (mm/s, default: 3.4)
    filament_cooling_final_speed: float

    # Initial speed for cooling moves. (mm/s, default: 2.2)
    filament_cooling_initial_speed: float

    # Number of back-and-forth cooling moves. (default: 4)
    filament_cooling_moves: int

    # Filament cost per kg for statistics. (default: 0)
    filament_cost: float

    # Filament density for statistics. (g/cm³, default: 0)
    filament_density: float

    # Filament diameter (mm, default: 1.75)
    filament_diameter: float

    # Max speed for infill with self-intersections. 0 = no limit. (mm/s, default: 0)
    filament_infill_max_crossing_speed: float

    # Max speed for infill without self-intersections. 0 = no limit. (mm/s, default: 0)
    filament_infill_max_speed: float

    # Time to load new filament during tool change (s, default: 0)
    filament_load_time: int

    # Speed for loading filament on wipe tower (mm/s, default: 28)
    filament_loading_speed: float

    # Speed at start of filament loading (mm/s, default: 3)
    filament_loading_speed_start: float

    # Maximum volumetric speed for this filament (mm³/s, default: 0)
    filament_max_volumetric_speed: float

    # Minimal purge volume on wipe tower after tool change (mm³, default: 15)
    filament_minimal_purge_on_wipe_tower: float
    # Perform ramming for multitool printers (default: 0 = disabled)
    filament_multitool_ramming: bool = False

    # Flow used for ramming filament before toolchange (mm³/s, default: 10)
    filament_multitool_ramming_flow: float

    # Volume to be rammed before toolchange (mm³, default: 10)
    filament_multitool_ramming_volume: float

    # Notes regarding the filament (default: "")
    filament_notes: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Purge volume modifier for filament level (% of default, default: 100)
    filament_purge_multiplier: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Ramming parameters string used by RammingDialog (default provided)
    filament_ramming_parameters: str

    # Distance between closed loop endpoints to reduce seam. 0 = disabled (mm or %, default: 15)
    filament_seam_gap_distance: Annotated[
        float | None, BeforeValidator(convert_procents_to_float)
    ] = None

    filament_settings_id: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Filament shrinkage compensation in XY axis (% of scale, default: 0)
    filament_shrinkage_compensation_xy: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Filament shrinkage compensation in Z axis (% of scale, default: 0)
    filament_shrinkage_compensation_z: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Soluble filament flag (default: 0 = False)
    filament_soluble: bool = False

    # Empty filament spool weight (g, default: 0)
    filament_spool_weight: float

    # Filament stamping movement distance (mm, default: 0)
    filament_stamping_distance: float

    # Speed used for stamping (mm/s, default: 20)
    filament_stamping_loading_speed: float

    # Delay after filament unload for tool change (s, default: 0)
    filament_toolchange_delay: int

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
    )

    # Time to unload filament during tool change (s, default: 0)
    filament_unload_time: int

    # Speed for unloading filament (mm/s, default: 90)
    filament_unloading_speed: float

    # Speed used immediately after ramming during unloading (mm/s, default: 100)
    filament_unloading_speed_start: float

    # Default base angle for infill orientation. (°, default: 45)
    fill_angle: float

    # Density of internal infill, 0% - 100%. (%, default: 20)
    fill_density: Annotated[float, BeforeValidator(convert_procents_to_float)]
    # Fill pattern for general low-density infill.
    # Options: rectilinear, alignedrectilinear, grid, triangles, stars, cubic, line, concentric, honeycomb, 3dhoneycomb,
    # gyroid, hilbertcurve, archimedeanchords, octagramspiral, adaptivecubic, supportcubic, lightning, zigzag
    # Default: stars
    fill_pattern: Literal[
        "rectilinear",
        "alignedrectilinear",
        "grid",
        "triangles",
        "stars",
        "cubic",
        "line",
        "concentric",
        "honeycomb",
        "3dhoneycomb",
        "gyroid",
        "hilbertcurve",
        "archimedeanchords",
        "octagramspiral",
        "adaptivecubic",
        "supportcubic",
        "lightning",
        "zigzag",
    ]

    # First layer acceleration above raft (mm/s², default: 0). 0 = disabled.
    first_layer_acceleration_over_raft: float

    # First layer acceleration (mm/s², default: 0). 0 = disabled.
    first_layer_acceleration: float

    # Heated bed temperature for first layer (°C, default: 0). 0 = disabled.
    first_layer_bed_temperature: float

    # Manual extrusion width for first layer. Zero = default. Can be percentage (default: 200%)
    first_layer_extrusion_width: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Thicker first layer for low layer heights to improve adhesion. (mm, default: 0.35)
    first_layer_height: float

    # Solid infill speed for first layer (mm/s or %, default: 0). 0 = use "First layer speed" value.
    first_layer_infill_speed: float

    # Overall first layer print speed (mm/s or %, default: 30)
    first_layer_speed: float

    # First layer speed above raft (mm/s or %, default: 30)
    first_layer_speed_over_raft: float

    # Nozzle temperature for first layer (°C, default: 200). 0 = disabled
    first_layer_temperature: float

    # Layer at which fan reaches full speed. 0 = ignore (default: 0)
    full_fan_speed_layer: int

    # Fuzzy skin type. Options: none, external, all; default: none
    fuzzy_skin: Literal["none", "external", "all"] = "none"

    # Distance between fuzzy skin points along the perimeter. Smaller distance = more points. (mm, default: 0.8)
    fuzzy_skin_point_dist: float

    # Maximum offset distance for each skin point, perpendicular to the perimeter wall. (mm, default: 0.3)
    fuzzy_skin_thickness: float

    # Enables filling of gaps between perimeters and inner-most perimeters & infill.
    gap_fill_enabled: bool = False

    # Speed for filling small gaps using short zigzag moves. Keep low to reduce shaking/resonance. Zero = disable. (mm/s, default: 20)
    gap_fill_speed: float = Field(ge=0)

    # Enable G-code comments
    gcode_comments: bool = False

    # G-code flavor for printer firmware (default: reprap)
    gcode_flavor: Literal["reprap"] | str

    # Label objects in G-code (disabled, octoprint, firmware; default: disabled)
    gcode_label_objects: Literal["disabled", "octoprint", "firmware"] | None = (
        None
    )

    # Max deviation for exported G-code paths (mm, default: 0.0125)
    gcode_resolution: float

    # G-code find/replace substitutions (default: empty)
    gcode_substitutions: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Increase extruder motor current during filament swap
    high_current_on_filament_swap: bool = False

    # Acceleration for infill (mm/s², default: 0). 0 = disabled.
    infill_acceleration: float

    # Length of perimeter segment to anchor infill lines. 0 disables anchoring. (mm or %, default: 600)
    infill_anchor: Annotated[float, BeforeValidator(convert_procents_to_float)]

    # Maximum length of perimeter segment for anchoring infill. 0 disables. (mm or %, default: 50)
    infill_anchor_max: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Combine infill and speed up print by extruding thicker layers while preserving perimeters. (layers, default: 1)
    infill_every_layers: int

    # The extruder to use when printing infill. (default: 1)
    infill_extruder: int

    # Manual extrusion width for infill. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    infill_extrusion_width: float

    # Print infill before perimeters
    infill_first: bool = False

    # Additional overlap between infill and perimeters for better bonding. (mm or %, default: 25)
    infill_overlap: Annotated[float, BeforeValidator(convert_procents_to_float)]

    # Speed for printing internal fill. Zero = auto. (mm/s, default: 80)
    infill_speed: float = Field(ge=0)

    # Force generation of solid shells between adjacent materials/volumes (useful for multi-extruder prints).
    interface_shells: bool = False

    # Generate interlocking beam structure where different filaments touch.
    interlocking_beam: bool = False

    # Number of layers for interlocking beams. (default: 2)
    interlocking_beam_layer_count: int

    # Width of interlocking structure beams. (mm, default: 0.8)
    interlocking_beam_width: float

    # Distance from outside of model where interlocking is not generated, in cells. (default: 2)
    interlocking_boundary_avoidance: int

    # Distance from filament boundary to generate interlocking structure, in cells. (default: 2)
    interlocking_depth: int

    # Orientation of interlocking beams. (°, default: 22.5)
    interlocking_orientation: float

    # Enable ironing of the top layers with the hot print head for a smooth surface.
    ironing: bool = False

    # Percent of flow rate relative to object's normal layer height. (%, default: 15)
    ironing_flowrate: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Distance between ironing lines. (mm, default: 0.1)
    ironing_spacing: float

    # Ironing Type. Options: top, topmost, solid; default: top
    ironing_type: Literal["top", "topmost", "solid"]

    # Custom G-code inserted at every layer change
    layer_gcode: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Controls the height of layers. Thinner layers = better accuracy but longer print. (mm, default: 0.3)
    layer_height: float

    # How to apply the Machine Limits. Options: emit_to_gcode, time_estimate_only, ignore; default: time_estimate_only
    machine_limits_usage: Literal[
        "emit_to_gcode", "time_estimate_only", "ignore"
    ]

    # Maximum acceleration of the E axis (mm/s², default: 10000,5000)
    machine_max_acceleration_e: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration when extruding (mm/s², default: 1500,1250)
    machine_max_acceleration_extruding: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration when retracting. Not used for RepRapFirmware. (mm/s², default: 1500,1250)
    machine_max_acceleration_retracting: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration for travel moves. (mm/s², default: 1500,1250)
    machine_max_acceleration_travel: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration of the X axis (mm/s², default: 9000,1000)
    machine_max_acceleration_x: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration of the Y axis (mm/s², default: 9000,1000)
    machine_max_acceleration_y: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum acceleration of the Z axis (mm/s², default: 500,200)
    machine_max_acceleration_z: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum feedrate of the E axis (mm/s, default: 120,120)
    machine_max_feedrate_e: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum feedrate of the X axis (mm/s, default: 500,200)
    machine_max_feedrate_x: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum feedrate of the Y axis (mm/s, default: 500,200)
    machine_max_feedrate_y: Annotated[
        tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
    ]

    # Maximum feedrate of the Z axis (mm/s, default: 12,12)
    machine_max_feedrate_z: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum jerk of the E axis (mm/s, default: 2.5,2.5)
    machine_max_jerk_e: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum jerk of the X axis (mm/s, default: 10,10)
    machine_max_jerk_x: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum jerk of the Y axis (mm/s, default: 10,10)
    machine_max_jerk_y: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum jerk of the Z axis (mm/s, default: 0.2,0.4)
    machine_max_jerk_z: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum Junction Deviation (M205 J). Applies only if JD > 0 on Marlin. Used for time estimates and G-code Viewer speeds instead of Jerk. (mm, default: 0,0)
    machine_max_junction_deviation: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Minimum feedrate when extruding (M205 S) (mm/s, default: 0,0)
    machine_min_extruding_rate: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Minimum travel feedrate (M205 T) (mm/s, default: 0,0)
    machine_min_travel_rate: Annotated[
        Annotated[
            tuple[float, float], BeforeValidator(convert_string_to_float_tuple)
        ],
        BeforeValidator(convert_string_to_float_tuple),
    ]

    # Maximum fan speed (%, default: 100)
    max_fan_speed: float

    # Maximum printable layer height (mm, default: 0). 0 = limited to 75% of nozzle diameter
    max_layer_height: float

    # Maximum printable Z height (mm, default: 200)
    max_print_height: float

    # Maximum print speed (mm/s, default: 80)
    max_print_speed: float

    # Limit speed of change in extrusion rate for transition from higher to lower speed. (mm³/s², default: 0)
    max_volumetric_extrusion_rate_slope_negative: float

    # Limit speed of change in extrusion rate for transition from lower to higher speed. (mm³/s², default: 0)
    max_volumetric_extrusion_rate_slope_positive: float

    # Maximum volumetric speed supported by the extruder. (mm³/s, default: 0)
    max_volumetric_speed: float

    # Width of perimeter replacing thin features. Can be percentage. (mm or %, default: 85)
    min_bead_width: Annotated[float, BeforeValidator(convert_procents_to_float)]

    # Minimum PWM for the fan. (%, default: 35)
    min_fan_speed: int

    # Minimum thickness of thin features. Can be percentage. (mm or %, default: 25)
    min_feature_size: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Minimum printable layer height for the extruder. (mm, default: 0.07)
    min_layer_height: float

    # Minimum print speed below which scaling is not applied. (mm/s, default: 10)
    min_print_speed: float = Field(ge=0)

    # Minimum skirt loops to consume filament. Applies to each extruder in multi-extruder setups. (mm, default: 0)
    min_skirt_length: float = Field(ge=0)

    # Interlocking depth of segmented region. Zero disables. (mm, default: 0)
    mmu_segmented_region_interlocking_depth: float

    # Maximum width of segmented region. Zero disables. (mm, default: 0)
    mmu_segmented_region_max_width: float

    # Purging volume on the wipe tower. (mm³, default: 140)
    multimaterial_purging: float

    # Personal notes added to G-code header comments.
    notes: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Diameter of the extruder nozzle. (mm, default: 0.4)
    nozzle_diameter: float

    # High flow nozzles allow higher print speeds. (default: 0)
    nozzle_high_flow: bool = False

    objects_info: Json

    # Use only one perimeter on the first layer.
    only_one_perimeter_first_layer: bool = False

    # Disable retraction when travel path does not cross perimeters.
    only_retract_when_crossing_perimeters: bool = False

    # Drops inactive extruder temperature to prevent oozing.
    ooze_prevention: bool = False

    # Template for output filename using configuration variables.
    output_filename_format: str

    # Speed for printing solid infill above bridges. Zero = use solid infill speed. Percentage = over solid infill speed. (mm/s or %, default: 0)
    over_bridge_speed: float = Field(ge=0)

    # Fan speed for overhang size 0%. (%, default: 0)
    overhang_fan_speed_0: int

    # Fan speed for overhang size 1%. (%, default: 0)
    overhang_fan_speed_1: int

    # Fan speed for overhang size 2%. (%, default: 0)
    overhang_fan_speed_2: int

    # Fan speed for overhang size 3%. (%, default: 0)
    overhang_fan_speed_3: int

    # Speed for overhangs (0 = full overhang, 100 = no overhang). Speeds interpolated linearly. Percentage = over external perimeter speed. (mm/s or %, default: 15)
    overhang_speed_0: float = Field(ge=0)

    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 15)
    overhang_speed_1: float = Field(ge=0)

    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 20)
    overhang_speed_2: float = Field(ge=0)

    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 25)
    overhang_speed_3: float = Field(ge=0)

    # Experimental: adjust flow for overhangs, apply bridge speed, and enable fan.
    overhangs: bool = False

    # Distance of extruder tip from filament parking position when unloaded. (mm, default: 92)
    parking_pos_retraction: float

    # G-code used to pause print. (default: M601)
    pause_print_gcode: str | Literal["M601"]

    # Acceleration used for perimeters. Set zero to disable. (mm/s², default: 0)
    perimeter_acceleration: float

    # The extruder to use when printing perimeters and brim. First extruder is 1. (default: 1)
    perimeter_extruder: int

    # Manual extrusion width for perimeters. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    perimeter_extrusion_width: float

    # Perimeter engine. classic = constant width, arachne = variable width. Affects concentric infill. (classic, arachne; default: arachne)
    perimeter_generator: Literal["classic", "arachne"] | str

    # Speed for perimeters (contours/vertical shells). Zero = auto. (mm/s, default: 60)
    perimeter_speed: float = Field(ge=0)

    # Number of perimeters per layer. May increase automatically for sloping surfaces if Extra Perimeters enabled. (minimum, default: 3)
    perimeters: int

    physical_printer_settings_id: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Absolute paths of scripts to process output G-code. Separate multiple scripts with semicolon. (default: None)
    post_process: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Print loops clockwise instead of counterclockwise.
    prefer_clockwise_movements: bool = False

    print_settings_id: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Type of the printer.
    printer_model: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Notes regarding the printer.
    printer_notes: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    printer_settings_id: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Printer technology. Options: FFF, SLA; default: FFF
    printer_technology: Literal["FFF", "SLA"]

    # The vertical distance between object and raft. Ignored for soluble interface. (mm, default: 0.1)
    raft_contact_distance: float

    # Expansion of the raft in XY plane for better stability. (mm, default: 1.5)
    raft_expansion: float

    # Density of the first raft or support layer. (%, default: 90%)
    raft_first_layer_density: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0, le=100)

    # Expansion of the first raft or support layer to improve adhesion to print bed. (mm, default: 3)
    raft_first_layer_expansion: float = Field(ge=0)

    # The object will be raised by this number of layers, and support material will be generated under it. (layers, default: 0)
    raft_layers: int = Field(ge=0)

    # Emit M73 P[percent] R[remaining minutes] for firmware to show accurate remaining time. Only Prusa i3 MK3 recognizes it.
    remaining_times: bool = False

    # Minimum detail resolution for input model simplification. Set 0 to disable simplification. (mm, default: 0)
    resolution: float

    # Retraction not triggered for travel moves shorter than this length. (mm, default: 2)
    retract_before_travel: float = Field(ge=0)

    # Quick retract before wipe movement with Bowden extruders. (%, default: 0)
    retract_before_wipe: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0)

    # Enforce retraction whenever a Z move occurs. 0 = disabled. (default: 0)
    retract_layer_change: int = Field(ge=0)

    # Retraction distance when triggered. Measured on raw filament. Zero = disable. (mm, default: 2)
    retract_length: float

    # Retraction distance before tool change. Measured on raw filament. Zero = disable. (mm, default: 10)
    retract_length_toolchange: float

    # Lift height before travel. (mm, default: 0)
    retract_lift: float

    # Apply Z lift only above specified Z. (mm, default: 0)
    retract_lift_above: float

    # Apply Z lift only below specified Z. (mm, default: 0)
    retract_lift_below: float

    # Additional filament pushed after travel retraction. Rarely needed. (mm, default: 0)
    retract_restart_extra: float

    # Additional filament pushed after retraction on tool change. (mm, default: 0)
    retract_restart_extra_toolchange: float

    # Retraction speed (applies to extruder motor). (mm/s, default: 40)
    retract_speed: float = Field(ge=0)

    # Extend scarf around entire perimeter length.
    scarf_seam_entire_loop: bool = False

    # Length of scarf joint. (mm, default: 20)
    scarf_seam_length: float

    # Maximum length of any scarf joint segment. (mm, default: 1)
    scarf_seam_max_segment_length: float

    # Use scarf joint on inner perimeters.
    scarf_seam_on_inner_perimeters: bool = False

    # Only use scarf joint on smooth perimeters.
    scarf_seam_only_on_smooth: bool = False

    # Where to place scarf joint seam. Options: nowhere, contours, everywhere; default: nowhere
    scarf_seam_placement: Literal["nowhere", "contours", "everywhere"]

    # Start height of scarf joint as fraction of current layer height. (%, default: 0)
    scarf_seam_start_height: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Distance between endpoints of a closed loop perimeter. Positive = shorten loop, Negative = extend. Can be percentage of nozzle diameter. Zero disables feature. (mm or %, default: 15)
    seam_gap_distance: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Position of perimeter starting points. Options: random, nearest, aligned, rear; default: aligned
    seam_position: Literal["random", "nearest", "aligned", "rear"]

    # Enable stealth mode if firmware supports it.
    silent_mode: bool = False

    # Printer multiplexes filaments into a single hot end.
    single_extruder_multi_material: bool = False

    # Prime all printing extruders at the front edge of the bed at the start of the print.
    single_extruder_multi_material_priming: bool = False

    # Distance between skirt and brim or objects. (mm, default: 6)
    skirt_distance: float = Field(ge=0)

    # Height of skirt in layers. (layers, default: 1)
    skirt_height: int = Field(ge=0)

    # Number of skirt loops. Zero disables skirt. (default: 1)
    skirts: int = Field(ge=0)

    # Fills cracks smaller than 2x gap closing radius during mesh slicing. (mm, default: 0.049)
    slice_closing_radius: float

    # Slicing mode. Options: regular, even_odd, close_holes; default: regular
    slicing_mode: Literal["regular", "even_odd", "close_holes"] | str

    # If layer print time is below this (seconds), print speed is scaled down to extend duration. (default: 5)
    slowdown_below_layer_time: float

    # Speed for small perimeters (radius <= 6.5mm, usually holes). Can be percentage of perimeter speed. Zero = auto. (mm/s or %, default: 15)
    small_perimeter_speed: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0)

    # Acceleration used for solid infill. Zero = use infill acceleration. (mm/s², default: 0)
    solid_infill_acceleration: float

    # Force solid infill for regions smaller than this area. (mm², default: 70)
    solid_infill_below_area: float

    # Force solid layer every given number of layers. Zero = disable. (layers, default: 0)
    solid_infill_every_layers: int

    # The extruder to use when printing solid infill. (default: 1)
    solid_infill_extruder: int

    # Manual extrusion width for solid infill. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    solid_infill_extrusion_width: float

    # Speed for solid regions (top/bottom/internal horizontal shells). Can be percentage of infill speed. Zero = auto. (mm/s or %, default: 20)
    solid_infill_speed: float = Field(ge=0)

    # Enable single-walled object printing with gradual Z raise to remove seam. Requires single perimeter, no infill, no top solid layers, no support.
    spiral_vase: bool = False

    # Inner seams shifted backwards based on depth, forming zigzag pattern.
    staggered_inner_seams: bool = False

    # Temperature difference for inactive extruder. Ignored if idle_temperature is defined in filament settings. (∆°C, default: -5)
    standby_temperature_delta: float

    # Custom start G-code inserted at beginning for specific filament.
    start_filament_gcode: str

    # Custom start G-code inserted at beginning of print.
    start_gcode: str

    # Enable support material generation.
    support_material: bool = False

    # Rotate support material pattern on the horizontal plane. (°, default: 0)
    support_material_angle: float

    # If checked, supports will be generated automatically based on the overhang threshold.
    # If unchecked, supports will be generated inside "Support Enforcer" volumes only.
    support_material_auto: bool = False

    # Vertical distance between object top surface and support material interface.
    # If set to zero, support_material_contact_distance will be used for both top and bottom. (mm, default: 0)
    support_material_bottom_contact_distance: float

    # Number of interface layers between object and support material. Set -1 to use support_material_interface_layers. (layers, default: -1)
    support_material_bottom_interface_layers: int

    # Only create support if it lies on a build plate. Don't create support on a print.
    support_material_buildplate_only: bool = False

    # For snug supports, merge support regions using morphological closing. Gaps smaller than this will be filled. (mm, default: 2)
    support_material_closing_radius: float

    # Vertical distance between object and support material interface. Setting to 0 prevents bridge flow for first object layer. (mm, default: 0.2)
    support_material_contact_distance: float

    # Generate support material for the specified number of layers from bottom regardless of normal support or angle threshold. (layers, default: 0)
    support_material_enforce_layers: int

    # Cover the top contact layer of supports with loops. Disabled by default.
    support_material_interface_contact_loops: bool = False

    # Number of interface layers between object and support material. (layers, default: 3)
    support_material_interface_layers: int = Field(ge=0)

    # Pattern used to generate support interface. (auto, rectilinear, concentric; default: rectilinear)
    support_material_interface_pattern: Literal[
        "auto", "rectilinear", "concentric"
    ]

    # Spacing between interface lines. Zero gives a solid interface. (mm, default: 0)
    support_material_interface_spacing: float = Field(ge=0)

    # Speed for printing support interface layers. Can be a percentage of support material speed. (mm/s or %, default: 100)
    support_material_interface_speed: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Pattern used to generate support material. (rectilinear, rectilinear-grid, honeycomb; default: rectilinear)
    support_material_pattern: Literal[
        "rectilinear", "rectilinear-grid", "honeycomb"
    ]

    # Spacing between support material lines. (mm, default: 2.5)
    support_material_spacing: float

    # Speed for printing support material. (mm/s, default: 60)
    support_material_speed: float

    # Style/shape of support towers. grid = stable, snug = material-saving, organic = variable. (grid, snug, organic; default: grid)
    support_material_style: Literal["grid", "snug", "organic"]

    # Synchronize support layers with object layers (useful for multi-material printers). Requires top contact Z distance = 0.
    support_material_synchronize_layers: bool = False

    # Supports are not generated for overhangs with slope above this threshold. 0 = auto. (°, default: 0)
    support_material_threshold: float

    # Add a sheath (single perimeter line) around base support to improve reliability.
    support_material_with_sheath: bool = False

    # XY separation between object and support. Can be % of external perimeter width. (mm or %, default: 50)
    support_material_xy_spacing: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Maximum angle of tree branches when avoiding the model. Lower = vertical/stable, higher = more reach. (°, default: 40)
    support_tree_angle: float

    # Preferred angle of tree branches when they do not avoid the model. (°, default: 25)
    support_tree_angle_slow: float

    # Diameter of thinnest branches of organic support. Branches toward base are thicker. (mm, default: 2)
    support_tree_branch_diameter: float = Field(ge=0)

    # Angle of branches' diameter as they thicken toward bottom. 0 = uniform thickness. (°, default: 5)
    support_tree_branch_diameter_angle: float

    # Branches with area larger than circle of this diameter get double walls. 0 = no double walls. (mm, default: 3)
    support_tree_branch_diameter_double_wall: int = Field(ge=0)

    # Distance between branches touching the model. Smaller = more contact, harder removal. (default: 1)
    support_tree_branch_distance: float = Field(ge=0)

    # Branch tip diameter for organic supports. (mm, default: 0.8)
    support_tree_tip_diameter: float = Field(ge=0)

    # Adjust density of support tips. Higher = better overhangs but harder removal. Use top support interfaces for dense needs. (%, default: 15)
    support_tree_top_rate: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0, le=100)

    # Nozzle temperature for layers after first. Zero disables temperature control in output G-code. (°C, default: 200)
    temperature: float

    # Custom G-code template to be used.
    template_custom_gcode: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # If enabled, bridges are more reliable but may look worse. Disabled = better-looking bridges, shorter reliable distances.
    thick_bridges: bool = False

    # Detect single-width walls (collapse two-extrusion areas into a single trace).
    thin_walls: bool = False

    # Picture sizes to store in G-code/SL1 files. Format: "XxY/EXT, XxY/EXT,...". Supported: PNG, QOI, JPG.
    thumbnails: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Format of G-code thumbnails. Options: PNG, JPG, QOI. Default: PNG
    thumbnails_format: Literal["PNG", "JPG", "QOI"] | str

    # Custom code inserted before every toolchange. Supports placeholders: {toolchange_z}, {previous_extruder}, {next_extruder}, etc.
    toolchange_gcode: Annotated[
        str | None, BeforeValidator(convert_empty_string_to_none)
    ] = None

    # Fill pattern for top infill (only affects top visible layer).
    # Options same as bottom-fill-pattern. Default: monotonic
    top_fill_pattern: (
        Literal[
            "rectilinear",
            "monotonic",
            "monotoniclines",
            "alignedrectilinear",
            "concentric",
            "hilbertcurve",
            "archimedeanchords",
            "octagramspiral",
        ]
        | str
    )

    # Manual extrusion width for top infill. Zero = default (nozzle diameter). Can be percentage. (mm or %, default: 0)
    top_infill_extrusion_width: float

    # Use only one perimeter on flat top surface. Options: none, top, topmost; default: none
    top_one_perimeter_type: Literal["none", "top", "topmost"]

    # Acceleration used for top solid infill. Zero = use solid infill value. (mm/s², default: 0)
    top_solid_infill_acceleration: float

    # Speed for top solid layers (uppermost external layers only). Can be percentage of solid infill speed. Zero = auto. (mm/s or %, default: 15)
    top_solid_infill_speed: float = Field(ge=0)

    # Number of solid layers to generate on top surfaces. (default: 3)
    top_solid_layers: int

    # Minimum thickness of top shell. Top solid layers may increase if needed to prevent pillowing. (mm, default: 0)
    top_solid_min_thickness: float

    # Acceleration used for travel moves. Zero = disable. (mm/s², default: 0)
    travel_acceleration: float = Field(ge=0)

    # Detect obstacles and lift nozzle before them. (default: 0)
    travel_lift_before_obstacle: bool = Field(ge=0)

    # Maximum lift height during ramping lift. (mm, default: 0)
    travel_max_lift: float = Field(ge=0)

    # Generate ramping lift instead of direct vertical lift. (default: 0)
    travel_ramping_lift: bool = False

    # Acceleration used for short travel moves. (mm/s², default: 0)
    travel_short_distance_acceleration: float = Field(ge=0)

    # Slope of the ramp in initial travel phase. (°, default: 0)
    travel_slope: float

    # Speed for travel moves. (mm/s, default: 130)
    travel_speed: float = Field(ge=0)

    # Speed for Z-axis movements. Zero = use regular travel speed. (mm/s, default: 0)
    travel_speed_z: float = Field(ge=0)

    # Use G10/G11 to let firmware handle retraction.
    use_firmware_retraction: bool = False

    # Use relative E values. Default is absolute.
    use_relative_e_distances: bool = False

    # Output E values in cubic millimeters. Requires firmware support.
    use_volumetric_e: bool = False

    # Enable variable layer height. Enabled by default.
    variable_layer_height: bool = False

    # Number of perimeters counted from center for variation distribution. (default: 1)
    wall_distribution_count: int

    # Angle to create transitions between perimeter counts. (°, default: 10)
    wall_transition_angle: float

    # Margin to prevent frequent transitions between perimeter counts. Can be percentage. (mm or %, default: 25)
    wall_transition_filter_deviation: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Space allotted for splitting/joining perimeter segments when transitioning. Can be percentage. (mm or %, default: 100)
    wall_transition_length: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ]

    # Matrix of volumes in mm³ to purge new filament for any tool pair.
    wiping_volumes_matrix: Annotated[
        list[float], BeforeValidator(convert_list_of_values_to_list_of_float)
    ]

    # Use a custom wiping volume matrix.
    wiping_volumes_use_custom_matrix: bool = False

    # Grow/shrink object in XY plane. Negative = inwards, positive = outwards. (mm, default: 0)
    xy_size_compensation: float

    # Offset to add/subtract from all Z coordinates to compensate for endstop position. (mm, default: 0)
    z_offset: float

    # Fill pattern for bottom infill (only affects bottom external visible layer).
    # Options: rectilinear, monotonic, monotoniclines, alignedrectilinear, concentric, hilbertcurve, archimedeanchords, octagramspiral
    # Default: monotonic
    bottom_fill_pattern: Literal[
        "rectilinear",
        "monotonic",
        "monotoniclines",
        "alignedrectilinear",
        "concentric",
        "hilbertcurve",
        "archimedeanchords",
        "octagramspiral",
    ]

    # Number of solid layers to generate on bottom surfaces. (default: 3)
    bottom_solid_layers: int

    # Minimum thickness of bottom shell. Bottom solid layers may be increased if needed. (mm, default: 0)
    bottom_solid_min_thickness: float

    # Acceleration used for bridges (mm/s²). Zero disables. Default: 0
    bridge_acceleration: float

    # Move nozzle while retracting to minimize blobs. (default: 0)
    wipe: bool = False

    # Purging after toolchange will be done inside this object's infills.
    # This lowers the amount of waste but may result in longer print time due to additional travel moves.
    wipe_into_infill: bool = False

    # Object will be used to purge the nozzle after a toolchange to save material that
    # would otherwise end up in the wipe tower and decrease print time.
    # Colours of the objects will be mixed as a result.
    wipe_into_objects: bool = False

    # Use wipe tower for multi-material prints.
    wipe_tower: bool = False

    # Acceleration used for wipe tower. Zero = disable. (mm/s², default: 0)
    wipe_tower_acceleration: float = Field(ge=0)

    # Max distance between supports on sparse infill sections. (mm, default: 10)
    wipe_tower_bridging: float = Field(ge=0)

    # Wipe tower brim width. (mm, default: 2)
    wipe_tower_brim_width: float = Field(ge=0)

    # Apex angle of wipe tower cone. Larger = wider base. (°, default: 0)
    wipe_tower_cone_angle: float

    # Extra flow for purge lines on wipe tower. (%, default: 100)
    wipe_tower_extra_flow: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0, le=100)

    # The extruder to use for the perimeter of the wipe tower. 0 = use available extruder. (default: 0)
    wipe_tower_extruder: int

    # Spacing of purge lines on wipe tower. (%, default: 100)
    wipe_tower_extra_spacing: Annotated[
        float, BeforeValidator(convert_procents_to_float)
    ] = Field(ge=0, le=100)

    # Do not print wipe tower on layers without toolchanges.
    wipe_tower_no_sparse_layers: bool = False

    # Width of wipe tower. (mm, default: 60)
    wipe_tower_width: float = Field(ge=0)


class PSFDMSliceResult(BaseSlicerResult):
    estimated_first_layer_printing_time_normal_mode: Annotated[
        timedelta, BeforeValidator(convert_ps_time_to_timedelta)
    ]
    estimated_printing_time_normal_mode: Annotated[
        timedelta, BeforeValidator(convert_ps_time_to_timedelta)
    ]

    filament_used_cm3: float
    filament_used_mm: float
    filament_used_g: float = 0
    filament_cost_value: float = 0

    total_filament_cost: float
    total_filament_used_for_wipe_tower_g: float
    total_filament_used_g: float

    slicer_run_steps: list[PrusaSlicerFDMStatusEnum]
    slicer_run_warnings: dict[PrusaSlicerFDMStatusEnum, str]
    slice_time: timedelta

    gcode_path: FilePath

    slice_settings: PSFDMSliceResultSettings

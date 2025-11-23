from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["MiscOptions"]


class MiscOptions(BasePrusaSlicerOptions):
    # --arc-fitting
    # Enable G2/G3 moves in G-code. Options: disabled, emit_center; default: disabled
    arc_fitting: Literal["disabled", "emit_center"] | None = None

    # --autoemit-temperature-commands
    # Enable/disable automatic emission of temperature commands if custom Start G-code contains them
    autoemit_temperature_commands: bool = False

    # --avoid-crossing-curled-overhangs
    # Avoid areas where filament may curl up; slows down print and G-code generation
    avoid_crossing_curled_overhangs: bool = False

    # --avoid-crossing-perimeters
    # Optimize travel moves to minimize perimeter crossing; slows down print and G-code generation
    avoid_crossing_perimeters: bool = False

    # --bridge-acceleration N
    # Acceleration used for bridges (mm/s²). Zero disables. Default: 0
    bridge_acceleration: float | None = None

    # --bridge-fan-speed N
    # Fan speed enforced during bridges/overhangs (%). Default: 100
    bridge_fan_speed: int | None = None

    # --colorprint-heights N
    # Heights at which filament change occurs
    colorprint_heights: list[float] | None = None

    # --complete-objects
    # Complete one object before starting next in multi-object prints
    complete_objects: bool = False

    # --custom-parameters-filament ABCD
    # JSON string defining extra filament parameters for custom G-code
    custom_parameters_filament: str | None = None

    # --custom-parameters-print ABCD
    # JSON string defining extra print parameters for custom G-code
    custom_parameters_print: str | None = None

    # --custom-parameters-printer ABCD
    # JSON string defining extra printer parameters for custom G-code
    custom_parameters_printer: str | None = None

    # --default-acceleration N
    # Acceleration reset after role-specific values are used. 0 prevents resetting. (mm/s², default: 0)
    default_acceleration: float | None = None

    # --deretract-speed N
    # Speed for loading filament after retraction. 0 uses retraction speed. (mm/s, default: 0)
    deretract_speed: float | None = None

    # --draft-shield
    # Draft shield behavior: disabled, limited, enabled (default: disabled)
    draft_shield: Literal["disabled", "limited", "enabled"] | None = None

    # --duplicate-distance N
    # Distance for auto-arrange feature on plater. (mm, default: 6)
    duplicate_distance: float | None = None

    # --external-perimeter-acceleration N
    # Acceleration for external perimeters. 0 uses perimeter value. (mm/s², default: 0)
    external_perimeter_acceleration: float | None = None

    # --extra-loading-move N
    # Extra distance for loading filament. Positive = longer, negative = shorter. (mm, default: -2)
    extra_loading_move: float | None = None

    # --extrusion-multiplier N
    # Flow multiplier to adjust extrusion amount. (default: 1)
    extrusion_multiplier: float | None = None

    # Maximum printable layer height (mm, default: 0). 0 = limited to 75% of nozzle diameter
    max_layer_height: float | None = None

    # Maximum printable Z height (mm, default: 200)
    max_print_height: float | None = None

    # Maximum print speed (mm/s, default: 80)
    max_print_speed: float | None = None

    # --max-volumetric-extrusion-rate-slope-negative
    # Limit speed of change in extrusion rate for transition from higher to lower speed. (mm³/s², default: 0)
    max_volumetric_extrusion_rate_slope_negative: float | None = None

    # --max-volumetric-extrusion-rate-slope-positive
    # Limit speed of change in extrusion rate for transition from lower to higher speed. (mm³/s², default: 0)
    max_volumetric_extrusion_rate_slope_positive: float | None = None

    # --multimaterial-purging
    # Purging volume on the wipe tower. (mm³, default: 140)
    multimaterial_purging: float | None = None

    # --nozzle-high-flow
    # High flow nozzles allow higher print speeds. (default: 0)
    nozzle_high_flow: bool = False

    # --only-retract-when-crossing-perimeters
    # Disable retraction when travel path does not cross perimeters.
    only_retract_when_crossing_perimeters: bool = False

    # --output-filename-format
    # Template for output filename using configuration variables. (default: [input_filename_base].gcode)
    output_filename_format: (
        str | None | Literal["[input_filename_base].gcode"]
    ) = None

    # --perimeter-acceleration
    # Acceleration used for perimeters. Set zero to disable. (mm/s², default: 0)
    perimeter_acceleration: float | None = None

    # --post-process
    # Absolute paths of scripts to process output G-code. Separate multiple scripts with semicolon. (default: None)
    post_process: str | None = None

    # --prefer-clockwise-movements
    # Print loops clockwise instead of counterclockwise.
    prefer_clockwise_movements: bool = False

    # --preset-name ABCD
    # Name of a single preset.
    preset_name: str | None = None

    # --preset-names ABCD
    # Names of multiple presets related to the physical printer. Default: empty
    preset_names: str | None = None

    # --printer-model ABCD
    # Type of the printer.
    printer_model: str | None = None

    # --printer-notes ABCD
    # Notes regarding the printer.
    printer_notes: str | None = None

    # --printer-technology
    # Printer technology. Options: FFF, SLA; default: FFF
    printer_technology: Literal["FFF", "SLA"] | None = None

    # --printer-variant ABCD
    # Name of printer variant (e.g., nozzle diameter differences)
    printer_variant: str | None = None

    # --remaining-times
    # Emit M73 P[percent] R[remaining minutes] for firmware to show accurate remaining time. Only Prusa i3 MK3 recognizes it.
    remaining_times: bool = False

    # --resolution N
    # Minimum detail resolution for input model simplification. Set 0 to disable simplification. (mm, default: 0)
    resolution: float | None = None

    # --seam-gap-distance N
    # Distance between endpoints of a closed loop perimeter. Positive = shorten loop, Negative = extend. Can be percentage of nozzle diameter. Zero disables feature. (mm or %, default: 15)
    seam_gap_distance: float | None = None

    # --silent-mode
    # Enable stealth mode if firmware supports it.
    silent_mode: bool = False

    # --slowdown-below-layer-time N
    # If layer print time is below this (seconds), print speed is scaled down to extend duration. (default: 5)
    slowdown_below_layer_time: float | None = None

    # --solid-infill-acceleration N
    # Acceleration used for solid infill. Zero = use infill acceleration. (mm/s², default: 0)
    solid_infill_acceleration: float | None = None

    # --solid-layers N
    # Number of solid layers on top and bottom surfaces.
    solid_layers: int | None = None

    # --solid-min-thickness N
    # Minimum thickness of top/bottom shell. (mm)
    solid_min_thickness: float | None = None

    # --spiral-vase
    # Enable single-walled object printing with gradual Z raise to remove seam. Requires single perimeter, no infill, no top solid layers, no support.
    spiral_vase: bool = False

    # --staggered-inner-seams
    # Inner seams shifted backwards based on depth, forming zigzag pattern.
    staggered_inner_seams: bool = False

    # --thumbnails ABCD
    # Picture sizes to store in G-code/SL1 files. Format: "XxY/EXT, XxY/EXT,...". Supported: PNG, QOI, JPG.
    thumbnails: str | None = None

    # --thumbnails-format
    # Format of G-code thumbnails. Options: PNG, JPG, QOI. Default: PNG
    thumbnails_format: Literal["PNG", "JPG", "QOI"] | None = None

    # --use-firmware-retraction
    # Use G10/G11 to let firmware handle retraction.
    use_firmware_retraction: bool = False

    # --use-relative-e-distances
    # Use relative E values. Default is absolute.
    use_relative_e_distances: bool = False

    # --use-volumetric-e
    # Output E values in cubic millimeters. Requires firmware support.
    use_volumetric_e: bool = False

    # --variable-layer-height
    # Enable variable layer height. Enabled by default.
    variable_layer_height: bool = False

    # --z-offset N
    # Offset to add/subtract from all Z coordinates to compensate for endstop position. (mm, default: 0)
    z_offset: float | None = None

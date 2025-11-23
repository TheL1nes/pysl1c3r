from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["GcodeMiscOptions"]


class GcodeMiscOptions(BasePrusaSlicerOptions):
    # --before-layer-gcode ABCD
    # Custom G-code inserted before each layer change
    before_layer_gcode: str | None = None

    # --between-objects-gcode ABCD
    # Custom G-code inserted between objects when sequential printing
    between_objects_gcode: str | None = None

    # --binary-gcode
    # Enable binary G-code output if firmware supports it
    binary_gcode: bool = False

    # --color-change-gcode ABCD
    # G-code used for color change. Default: M600
    color_change_gcode: str | None = None

    # --end-filament-gcode ABCD
    # Filament-specific end G-code. (default: "; Filament-specific end gcode \n;END gcode for filament\n")
    end_filament_gcode: (
        str
        | Literal["; Filament-specific end gcode \n;END gcode for filament\n"]
        | None
    ) = None

    # --end-gcode ABCD
    # End G-code executed at end of print. (default: "M104 S0 ; turn off temperature\nG28 X0 ; home X axis\nM84 ; disable motors\n")
    end_gcode: (
        str
        | Literal[
            "M104 S0 ; turn off temperature\nG28 X0 ; home X axis\nM84 ; disable motors\n"
        ]
        | None
    ) = None

    # Enable G-code comments
    gcode_comments: bool = False

    # G-code flavor for printer firmware (default: reprap)
    gcode_flavor: Literal["reprap"] | str | None = None

    # Label objects in G-code (disabled, octoprint, firmware; default: disabled)
    gcode_label_objects: Literal["disabled", "octoprint", "firmware"] | None = (
        None
    )

    # Max deviation for exported G-code paths (mm, default: 0.0125)
    gcode_resolution: float | None = None

    # G-code find/replace substitutions (default: empty)
    gcode_substitutions: str | None = None

    # Custom G-code inserted at every layer change
    after_layer_gcode: str | None = None
    layer_gcode: str | None = None

    # --pause-print-gcode
    # G-code used to pause print. (default: M601)
    pause_print_gcode: str | None | Literal["M601"] = None

    # --start-filament-gcode ABCD
    # Custom start G-code inserted at beginning for specific filament. (default: "; Filament gcode\n")
    start_filament_gcode: str | None | Literal["; Filament gcode\n"] = None

    # --start-gcode ABCD
    # Custom start G-code inserted at beginning of print. (default: "G28 ; home all axes\nG1 Z5 F5000 ; lift nozzle\n")
    start_gcode: (
        str | None | Literal["G28 ; home all axes\nG1 Z5 F5000 ; lift nozzle\n"]
    ) = None

    # --template-custom-gcode ABCD
    # Custom G-code template to be used.
    template_custom_gcode: str | None = None

    # --toolchange-gcode ABCD
    # Custom code inserted before every toolchange. Supports placeholders: {toolchange_z}, {previous_extruder}, {next_extruder}, etc.
    toolchange_gcode: str | None = None

    # --notes
    # Personal notes added to G-code header comments.
    notes: str | None = None

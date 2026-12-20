# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, ClassVar, Literal

from pydantic import ConfigDict, Field, model_validator

from pysl1c3r.core import BasePrusaSlicerOptions


class PrintOptions(BasePrusaSlicerOptions):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
    )
    absolute_correction: float = Field(
        default=0.0,
        description="Will inflate or deflate the sliced 2D polygons according to the sign of the correction.",
    )
    arc_fitting: Literal["disabled", "emit_center"] = Field(
        default="disabled",
        description="Enable to get a G-code file which has G2 and G3 moves. G-code resolution will be used as the fitting tolerance.",
    )
    area_fill: Annotated[float, Field(ge=0.0)] = Field(
        default=35.0,
        description="The value is expressed as a percentage of the bed area. If the area of a particular layer is smaller than 'area_fill', then 'Below area fill threshold' parameters are used to determine the layer separation (tearing) procedure. Otherwise 'Above area fill threshold' parameters are used.",
    )
    autoemit_temperature_commands: bool = Field(
        default=True,
        description='When enabled, PrusaSlicer will check whether your custom Start G-Code contains G-codes to set extruder, bed or chamber temperature (M104, M109, M140, M190, M141 and M191). If so, the temperatures will not be emitted automatically so you\'re free to customize the order of heating commands and other custom actions. Note that you can use placeholder variables for all PrusaSlicer settings, so you can put a "M109 S[first_layer_temperature]" command wherever you want.\nIf your custom Start G-Code does NOT contain these G-codes, PrusaSlicer will execute the Start G-Code after heated chamber was set to its temperature, bed reached its target temperature and extruder just started heating.\n\nWhen disabled, PrusaSlicer will NOT emit commands to heat up extruder, bed or chamber, leaving all to Custom Start G-Code.',
    )
    automatic_extrusion_widths: bool = Field(
        default=False,
        description="Automatically calculates extrusion widths based on the nozzle diameter of the currently used extruder. This setting is essential for printing with different nozzle diameters.",
    )
    automatic_infill_combination: bool = Field(
        default=False,
        description="This feature automatically combines infill of several layers and speeds up your print by extruding thicker infill layers while preserving thin perimeters, thus maintaining accuracy.",
    )
    automatic_infill_combination_max_layer_height: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Maximum layer height for combining infill when automatic infill combining is enabled. Maximum layer height could be specified either as an absolute in millimeters value or as a percentage of nozzle diameter. For printing with different nozzle diameters, it is recommended to use percentage value over absolute value.",
    )
    avoid_crossing_curled_overhangs: bool = Field(
        default=False,
        description="Plan travel moves such that the extruder avoids areas where the filament may be curled up. This is mostly happening on steeper rounded overhangs and may cause a crash with the nozzle. This feature slows down both the print and the G-code generation.",
    )
    avoid_crossing_perimeters: bool = Field(
        default=False,
        description="Optimize travel moves in order to minimize the crossing of perimeters. This is mostly useful with Bowden extruders which suffer from oozing. This feature slows down both the print and the G-code generation.",
    )
    avoid_crossing_perimeters_max_detour: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="The maximum detour length for avoid crossing perimeters. If the detour is longer than this value, avoid crossing perimeters is not applied for this travel path. Detour length could be specified either as an absolute value or as percentage (for example 50%) of a direct travel path.",
    )
    bed_custom_model: str = ""
    bed_custom_texture: str = ""
    bed_shape: list[Annotated[tuple[float, float], Field(strict=False)]] = (
        Field(default=[(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)])
    )
    bed_temperature: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[0],
        description="Bed temperature for layers after the first one. Set this to zero to disable bed temperature control commands in the output.",
    )
    bed_temperature_extruder: Annotated[int, Field(ge=0.0, le=2147483647.0)] = (
        Field(
            default=0,
            description="The extruder which determines bed temperatures. Set to 0 to determine temperatures based on the first printing extruder of the first and the second layers.",
        )
    )
    before_layer_gcode: str = Field(
        default="",
        description="This custom code is inserted at every layer change, right before the Z move. Note that you can use placeholder variables for all Slic3r settings as well as [layer_num] and [layer_z].",
    )
    between_objects_gcode: str = Field(
        default="",
        description='This code is inserted between objects when using sequential printing. By default extruder and bed temperature are reset using non-wait command; however if M104, M109, M140 or M190 are detected in this custom code, Slic3r will not add temperature commands. Note that you can use placeholder variables for all Slic3r settings, so you can put a "M109 S[first_layer_temperature]" command wherever you want.',
    )
    binary_gcode: bool = Field(
        default=False,
        description="Enable, if the firmware supports binary G-code format (bgcode). To generate .bgcode files, make sure you have binary G-code enabled in Configuration->Preferences->Other.",
    )
    bottle_cost: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="Cost"
    )
    bottle_volume: Annotated[float, Field(ge=50.0)] = Field(
        default=1000.0, description="Bottle volume"
    )
    bottle_weight: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Bottle weight"
    )
    bottom_fill_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lightning",
        "line",
        "monotonic",
        "monotoniclines",
        "octagramspiral",
        "rectilinear",
        "stars",
        "supportcubic",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonic",
        description="Fill pattern for bottom infill. This only affects the bottom external visible layer, and not its adjacent solid shells.",
    )
    bottom_solid_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=3,
        description="Number of solid layers to generate on bottom surfaces.",
    )
    bottom_solid_min_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="The number of bottom solid layers is increased above bottom_solid_layers if necessary to satisfy minimum thickness of bottom shell.",
    )
    branchingsupport_base_diameter: Annotated[float, Field(ge=0.0, le=30.0)] = (
        Field(default=4.0, description="Diameter in mm of the pillar base")
    )
    branchingsupport_base_height: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="The height of the pillar base cone"
    )
    branchingsupport_base_safety_distance: Annotated[
        float, Field(ge=0.0, le=10.0)
    ] = Field(
        default=1.0,
        description="The minimum distance of the pillar base from the model in mm. Makes sense in zero elevation mode where a gap according to this parameter is inserted between the model and the pad.",
    )
    branchingsupport_buildplate_only: bool = Field(
        default=False,
        description="Only create support if it lies on a build plate. Don't create support on a print.",
    )
    branchingsupport_critical_angle: Annotated[
        float, Field(ge=0.0, le=90.0)
    ] = Field(
        default=45.0,
        description="The default angle for connecting support sticks and junctions.",
    )
    branchingsupport_head_front_diameter: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=0.4, description="Diameter of the pointing side of the head"
        )
    )
    branchingsupport_head_penetration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="How much the pinhead has to penetrate the model surface",
    )
    branchingsupport_head_width: Annotated[float, Field(ge=0.0, le=20.0)] = (
        Field(
            default=1.0,
            description="Width from the back sphere center to the front sphere center",
        )
    )
    branchingsupport_max_bridge_length: Annotated[float, Field(ge=0.0)] = Field(
        default=5.0, description="The max length of a bridge"
    )
    branchingsupport_max_bridges_on_pillar: Annotated[
        int, Field(ge=0.0, le=50.0)
    ] = Field(
        default=2,
        description="Maximum number of bridges that can be placed on a pillar. Bridges hold support point pinheads and connect to pillars as small branches.",
    )
    branchingsupport_max_pillar_link_distance: Annotated[
        float, Field(ge=0.0)
    ] = Field(
        default=10.0,
        description="The max distance of two pillars to get linked with each other. A zero value will prohibit pillar cascading.",
    )
    branchingsupport_max_weight_on_model: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=10.0,
            description="Maximum weight of sub-trees that terminate on the model instead of the print bed. The weight is the sum of the lenghts of all branches emanating from the endpoint.",
        )
    )
    branchingsupport_object_elevation: Annotated[
        float, Field(ge=0.0, le=150.0)
    ] = Field(
        default=5.0,
        description='How much the supports should lift up the supported object. If "Pad around object" is enabled, this value is ignored.',
    )
    branchingsupport_pillar_connection_mode: Literal[
        "cross", "dynamic", "zigzag"
    ] = Field(
        default="dynamic",
        description="Controls the bridge type between two neighboring pillars. Can be zig-zag, cross (double zig-zag) or dynamic which will automatically switch between the first two depending on the distance of the two pillars.",
    )
    branchingsupport_pillar_diameter: Annotated[
        float, Field(ge=0.0, le=15.0)
    ] = Field(default=1.0, description="Diameter in mm of the support pillars")
    branchingsupport_pillar_widening_factor: Annotated[
        float, Field(ge=0.0, le=1.0)
    ] = Field(
        default=0.5,
        description="Merging bridges or pillars into another pillars can increase the radius. Zero means no increase, one means full increase. The exact amount of increase is unspecified and can change in the future.",
    )
    branchingsupport_small_pillar_diameter_percent: Annotated[
        float, Field(ge=1.0, le=100.0)
    ] = Field(
        default=50.0,
        description="The percentage of smaller pillars compared to the normal pillar diameter which are used in problematic areas where a normal pilla cannot fit.",
    )
    bridge_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for bridges. Set zero to disable acceleration control for bridges.",
    )
    bridge_angle: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Bridging angle override. If left to zero, the bridging angle will be calculated automatically. Otherwise the provided angle will be used for all bridges. Use 180° for zero angle.",
    )
    bridge_fan_speed: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[100],
        description="This fan speed is enforced during all bridges and overhangs.",
    )
    bridge_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of plastic for bridging. You can decrease it slightly to pull the extrudates and prevent sagging, although default settings are usually good and you should experiment with cooling (use a fan) before tweaking this.",
    )
    bridge_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=60.0, description="Speed for printing bridges."
    )
    brim_separation: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Offset of brim from the printed object. The offset is applied after the elephant foot compensation.",
    )
    brim_type: Literal[
        "inner_only", "no_brim", "outer_and_inner", "outer_only"
    ] = Field(
        default="outer_only",
        description="The places where the brim will be printed around each object on the first layer.",
    )
    brim_width: Annotated[float, Field(ge=0.0, le=200.0)] = Field(
        default=0.0,
        description="The horizontal width of the brim that will be printed around each object on the first layer. When raft is used, no brim is generated (use raft_first_layer_expansion).",
    )
    chamber_minimal_temperature: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[0],
        description="Minimal chamber temperature that the printer waits for before the print starts. This allows to start the print before the nominal chamber temperature is reached.\nWhen set to zero, the minimal chamber temperature is not set in the G-code.",
    )
    chamber_temperature: list[Annotated[int, Field(ge=0.0, le=1000.0)]] = Field(
        default=[0],
        description="Required chamber temperature for the print.\nWhen set to zero, the nominal chamber temperature is not set in the G-code.",
    )
    color_change_gcode: str = Field(
        default="M600",
        description="This G-code will be used as a code for the color change",
    )
    colorprint_heights: list[float] = Field(
        default=[],
        description="Heights at which a filament change is to occur.",
    )
    compatible_printers: list[str] = Field(default=[])
    compatible_printers_condition: str = Field(
        default="",
        description="A boolean expression using the configuration values of an active printer profile. If this expression evaluates to true, this profile is considered compatible with the active printer profile.",
    )
    compatible_printers_condition_cummulative: list[str] = Field(default=[])
    compatible_prints: list[str] = Field(default=[])
    compatible_prints_condition: str = Field(
        default="",
        description="A boolean expression using the configuration values of an active print profile. If this expression evaluates to true, this profile is considered compatible with the active print profile.",
    )
    compatible_prints_condition_cummulative: list[str] = Field(default=[])
    complete_objects: bool = Field(
        default=False,
        description="When printing multiple objects or copies, this feature will complete each object before moving onto next one (and starting it from its bottom layer). This feature is useful to avoid the risk of ruined prints. Slic3r should warn and prevent you from extruder collisions, but beware.",
    )
    cooling: list[bool] = Field(
        default=[True],
        description="This flag enables the automatic cooling logic that adjusts print speed and fan speed according to layer printing time.",
    )
    cooling_perimeter_transition_distance: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[0.0],
        description="Distance in millimeters before non-slowed perimeters where the original unslowed print speed is restored. This reduces print quality issues when transitioning from heavily slowed feature to fast perimeter printing.",
    )
    cooling_slowdown_logic: list[
        Literal["consistent_surface", "proportional", "uniform_cooling"]
    ] = Field(
        default=["uniform_cooling"],
        description="Determines how the printer slows down layer printing when the minimum layer time isn't reached. 'Consistent surface' first tries to preserve the print speeds of the first two perimeters by slowing all other features. Only if this isn't sufficient, it also slows down those first two perimeters. 'Uniform cooling' slows down all print features, including the first two perimeters.",
    )
    cooling_tube_length: Annotated[float, Field(ge=0.0)] = Field(
        default=5.0,
        description="Length of the cooling tube to limit space for cooling moves inside it.",
    )
    cooling_tube_retraction: Annotated[float, Field(ge=0.0)] = Field(
        default=91.5,
        description="Distance of the center-point of the cooling tube from the extruder tip.",
    )
    custom_parameters_filament: list[str] = Field(
        default=[""],
        description="JSON-encoded string defining extra parameters, which can later be expanded in Custom G-code macro language. Each of the parameters is prepended by %1% prefix before it is passed into the parser. For example, defining '{\"my_key\": \"my_value\"}' allows to use '%1%_my_key'.\n\nThe JSON must be single level (no arrays and objects). All value types are allowed, but nulls will be rejected by the parser.",
    )
    custom_parameters_print: str = Field(
        default="",
        description="JSON-encoded string defining extra parameters, which can later be expanded in Custom G-code macro language. Each of the parameters is prepended by %1% prefix before it is passed into the parser. For example, defining '{\"my_key\": \"my_value\"}' allows to use '%1%_my_key'.\n\nThe JSON must be single level (no arrays and objects). All value types are allowed, but nulls will be rejected by the parser.",
    )
    custom_parameters_printer: str = Field(
        default="",
        description="JSON-encoded string defining extra parameters, which can later be expanded in Custom G-code macro language. Each of the parameters is prepended by %1% prefix before it is passed into the parser. For example, defining '{\"my_key\": \"my_value\"}' allows to use '%1%_my_key'.\n\nThe JSON must be single level (no arrays and objects). All value types are allowed, but nulls will be rejected by the parser.",
    )
    default_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will be reset to after the role-specific acceleration values are used (perimeter/infill). Set zero to prevent resetting acceleration at all.",
    )
    default_filament_profile: list[str] = Field(
        default=[],
        description="Default filament profile associated with the current printer profile. On selection of the current printer profile, this filament profile will be activated.",
    )
    default_print_profile: str = Field(
        default="",
        description="Default print profile associated with the current printer profile. On selection of the current printer profile, this print profile will be activated.",
    )
    default_sla_material_profile: str = Field(
        default="",
        description="Default print profile associated with the current printer profile. On selection of the current printer profile, this print profile will be activated.",
    )
    default_sla_print_profile: str = Field(
        default="",
        description="Default print profile associated with the current printer profile. On selection of the current printer profile, this print profile will be activated.",
    )
    delay_after_exposure: list[Annotated[float, Field(ge=0.0, le=30.0)]] = (
        Field(
            default=[0.0, 0.0],
            description="Delay after exposure before layer separation.",
        )
    )
    delay_before_exposure: list[Annotated[float, Field(ge=0.0, le=300.0)]] = (
        Field(
            default=[3.0, 3.0],
            description="Sets a fixed pause before an exposure of the new layer starts. This setting is ignored if 'Dynamic delay before exposure' is enabled.",
        )
    )
    delay_to_reflood: list[Annotated[float, Field(ge=0.0, le=300.0)]] = Field(
        default=[0.0, 0.0],
        description="Defines the pause between the separation movement (tilt down, Z-hop) and the return movement (tilt up). Increasing this time allows the resin more time to fully reflood the peeled-off layer.",
    )
    deretract_speed: list[float] = Field(
        default=[0.0],
        description="The speed for loading of a filament into extruder after retraction (it only applies to the extruder motor). If left to zero, the retraction speed is used.",
    )
    disable_fan_first_layers: list[Annotated[int, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[3],
            description="You can set this to a positive value to disable fan at all during the first layers, so that it does not make adhesion worse.",
        )
    )
    display_height: Annotated[float, Field(ge=1.0)] = Field(
        default=68.0, description="Height of the display"
    )
    display_mirror_x: bool = Field(
        default=True, description="Enable horizontal mirroring of output images"
    )
    display_mirror_y: bool = Field(
        default=False, description="Enable vertical mirroring of output images"
    )
    display_orientation: Literal["landscape", "portrait"] = Field(
        default="portrait",
        description="Set the actual LCD display orientation inside the SLA printer. Portrait mode will flip the meaning of display width and height parameters and the output images will be rotated by 90 degrees.",
    )
    display_pixels_x: Annotated[int, Field(ge=100.0, le=2147483647.0)] = Field(
        default=2560, description="Number of pixels in X"
    )
    display_pixels_y: Annotated[int, Field(ge=100.0, le=2147483647.0)] = Field(
        default=1440, description="Number of pixels in Y"
    )
    display_width: Annotated[float, Field(ge=1.0)] = Field(
        default=120.0, description="Width of the display"
    )
    dont_support_bridges: bool = Field(
        default=True,
        description="Experimental option for preventing support material from being generated under bridged areas.",
    )
    draft_shield: Literal["disabled", "enabled", "limited"] = Field(
        default="disabled",
        description="With draft shield active, the skirt will be printed skirt_distance from the object, possibly intersecting brim.\nEnabled = skirt is as tall as the highest printed object.\nLimited = skirt is as tall as specified by skirt_height.\nThis is useful to protect an ABS or ASA print from warping and detaching from print bed due to wind draft.",
    )
    duplicate_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=6.0,
        description="Distance used for the auto-arrange feature of the plater.",
    )
    dynamic_delay_before_profile: list[Literal["disabled", "neg0_2"]] = Field(
        default=["disabled", "disabled"],
        description="Switches between predefined algorithms that influence how the dynamic delay before exposure function behaves.",
    )
    dynamic_delay_before_timeout: list[
        Annotated[float, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[50.0, 50.0],
        description="Sets the maximum allowed time for waiting for the pressure sensors to stabilize during dynamic delay before exposure. Once this timeout expires, the printer starts exposing the next layer regardless of resin pressure stabilization.",
    )
    dynamic_tilt_down_profile: list[Literal["disabled", "first_peak"]] = Field(
        default=["disabled", "disabled"],
        description="Switches between predefined algorithms that influence how the dynamic tilt down function behaves.",
    )
    dynamic_tilt_up_profile: list[Literal["disabled", "threshold_slowdown"]] = (
        Field(
            default=["disabled", "disabled"],
            description="Switches between predefined algorithms that influence how the dynamic tilt up function behaves.",
        )
    )
    elefant_foot_compensation: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="The first layer will be shrunk in the XY plane by the configured value to compensate for the 1st layer squish aka an Elephant Foot effect.",
    )
    elefant_foot_min_width: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="Minimum width of features to maintain when doing elephant foot compensation.",
    )
    enable_dynamic_fan_speeds: list[bool] = Field(
        default=[False],
        description="This setting enables dynamic fan speed control on overhangs.",
    )
    enable_dynamic_overhang_speeds: bool = Field(
        default=False,
        description="This setting enables dynamic speed control on overhangs.",
    )
    end_filament_gcode: list[str] = Field(
        default=["; Filament-specific end gcode \n;END gcode for filament\n"],
        description="This end procedure is inserted at the end of the output file, before the printer end gcode (and before any toolchange from this filament in case of multimaterial printers). Note that you can use placeholder variables for all PrusaSlicer settings. If you have multiple extruders, the gcode is processed in extruder order.",
    )
    end_gcode: str = Field(
        default="M104 S0 ; turn off temperature\nG28 X0  ; home X axis\nM84     ; disable motors\n",
        description="This end procedure is inserted at the end of the output file. Note that you can use placeholder variables for all PrusaSlicer settings.",
    )
    ensure_vertical_shell_thickness: Literal[
        "disabled", "enabled", "partial"
    ] = Field(
        default="enabled",
        description="Add solid infill near sloping surfaces to guarantee the vertical shell thickness (top+bottom solid layers).",
    )
    exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0, description="Exposure time"
    )
    external_perimeter_acceleration: float = Field(
        default=0.0,
        description="This is the acceleration your printer will use for external perimeters. Set zero to use the value for perimeters.",
    )
    external_perimeter_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for external perimeters. If left zero, default extrusion width will be used if set, otherwise 1.125 x nozzle diameter will be used. If expressed as percentage (for example 200%), it will be computed over layer height.",
    )
    external_perimeter_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="This separate setting will affect the speed of external perimeters (the visible ones). If expressed as percentage (for example: 80%) it will be calculated on the perimeters speed setting above. Set to zero for auto.",
    )
    external_perimeters_first: bool = Field(
        default=False,
        description="Print contour perimeters from the outermost one to the innermost one instead of the default inverse order.",
    )
    extra_loading_move: float = Field(
        default=-2.0,
        description="When set to zero, the distance the filament is moved from parking position during load is exactly the same as it was moved back during unload. When positive, it is loaded further,  if negative, the loading move is shorter than unloading.",
    )
    extra_perimeters: bool = Field(
        default=True,
        description="Add more perimeters when needed for avoiding gaps in sloping walls. Slic3r keeps adding perimeters, until more than 70% of the loop immediately above is supported.",
    )
    extra_perimeters_on_overhangs: bool = Field(
        default=False,
        description="Detect overhang areas where bridges cannot be anchored, and fill them with extra perimeter paths. These paths are anchored to the nearby non-overhang area when possible.",
    )
    extruder: (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None = Field(
        default=None,
        description="The extruder to use (unless more specific extruder settings are specified). This value overrides perimeter and infill extruders, but not the support extruders.",
    )
    extruder_clearance_height: Annotated[float, Field(ge=0.0)] = Field(
        default=20.0,
        description="Only used when 'Print Settings -> Complete individual objects' is active. Set this to the vertical distance between your nozzle tip and (usually) the X carriage rods. Used to check for collisions with previously printed objects and to prevent them when arranging.\nThe value is ignored for most Prusa printers, which come with more detailed extruder model.",
    )
    extruder_clearance_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=20.0,
        description="Only used when 'Print Settings -> Complete individual objects' is active. Set this to a radius of a nozzle-centered cylinder big enough to enclose the extruder assembly. Used to check for collisions with previously printed objects and to prevent them when arranging.\nThe value is ignored for most Prusa printers, which come with more detailed extruder model.",
    )
    extruder_colour: list[str] = Field(
        default=[""],
        description="This is only used in the Slic3r interface as a visual help.",
    )
    extruder_offset: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(
        default=[(0.0, 0.0)],
        description="If your firmware doesn't handle the extruder displacement you need the G-code to take it into account. This option lets you specify the displacement of each extruder with respect to the first one. It expects positive coordinates (they will be subtracted from the XY coordinate).",
    )
    extrusion_axis: str = Field(
        default="E",
        description="Use this option to set the axis letter associated to your printer's extruder (usually E but some printers use A).",
    )
    extrusion_multiplier: list[Annotated[float, Field(le=2.0)]] = Field(
        default=[1.0],
        description="This factor changes the amount of flow proportionally. You may need to tweak this setting to get nice surface finish and correct single wall widths. Usual values are between 0.9 and 1.1. If you think you need to change this more, check filament diameter and your firmware E steps.",
    )
    extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to allow a manual extrusion width. If left to zero, Slic3r derives extrusion widths from the nozzle diameter (see the tooltips for perimeter extrusion width, infill extrusion width etc). If expressed as percentage (for example: 230%), it will be computed over layer height.",
    )
    faded_layers: Annotated[int, Field(ge=3.0, le=20.0)] = Field(
        default=10,
        description="Number of the layers needed for the exposure time fade from initial exposure time to the exposure time",
    )
    fan_always_on: list[bool] = Field(
        default=[False],
        description="If this is enabled, fan will never be disabled and will be kept running at least at its minimum speed. Useful for PLA, harmful for ABS.",
    )
    fan_below_layer_time: list[Annotated[int, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[60],
            description="If layer print time is estimated below this number of seconds, fan will be enabled and its speed will be calculated by interpolating the minimum and maximum speeds.",
        )
    )
    fast_tilt_time: Annotated[float, Field(ge=0.0)] = Field(
        default=5.0, description="Time of the fast tilt"
    )
    filament_abrasive: list[bool] = Field(
        default=[False],
        description="This flag means that the material is abrasive and requires a hardened nozzle. The value is used by the printer to check it.",
    )
    filament_colour: list[str] = Field(
        default=["#29B2B2"],
        description="This is only used in the Slic3r interface as a visual help.",
    )
    filament_cooling_final_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[3.4],
        description="Cooling moves are gradually accelerating towards this speed.",
    )
    filament_cooling_initial_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[2.2],
            description="Cooling moves are gradually accelerating beginning at this speed.",
        )
    )
    filament_cooling_moves: list[
        Annotated[int, Field(ge=-2147483648.0, le=20.0)]
    ] = Field(
        default=[4],
        description="Filament is cooled by being moved back and forth in the cooling tubes. Specify desired number of these moves.",
    )
    filament_cost: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Enter your filament cost per kg here. This is only for statistical information.",
    )
    filament_density: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Enter your filament density here. This is only for statistical information. A decent way is to weigh a known length of filament and compute the ratio of the length to volume. Better is to calculate the volume directly through displacement.",
    )
    filament_deretract_speed: list[(float) | None] = Field(
        default=[0.0],
        description="The speed for loading of a filament into extruder after retraction (it only applies to the extruder motor). If left to zero, the retraction speed is used.",
    )
    filament_diameter: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.75],
        description="Enter your filament diameter here. Good precision is required, so use a caliper and do multiple measurements along the filament, then compute the average.",
    )
    filament_flush_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Extrusion speed used for flushing during a tool change. Used in custom toolchange G-code.",
    )
    filament_flush_volume: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Volume of filament to flush during a tool change. Used in custom toolchange G-code.",
    )
    filament_infill_max_crossing_speed: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[0.0],
        description="Maximum speed allowed for this filament while printing infill with self intersections in a single layer. Set to zero for no limit.",
    )
    filament_infill_max_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Maximum speed allowed for this filament while printing infill without any self intersections in a single layer. Set to zero for no limit.",
    )
    filament_load_time: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Time for the printer firmware (or the Multi Material Unit 2.0) to load a new filament during a tool change (when executing the T code). This time is added to the total print time by the G-code time estimator.",
    )
    filament_loading_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[28.0],
        description="Speed used for loading the filament on the wipe tower.",
    )
    filament_loading_speed_start: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[3.0],
        description="Speed used at the very beginning of loading phase.",
    )
    filament_max_volumetric_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[0.0],
            description="Maximum volumetric speed allowed for this filament. Limits the maximum volumetric speed of a print to the minimum of print and filament volumetric speed. Set to zero for no limit.",
        )
    )
    filament_minimal_purge_on_wipe_tower: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[15.0],
        description="After a tool change, the exact position of the newly loaded filament inside the nozzle may not be known, and the filament pressure is likely not yet stable. Before purging the print head into an infill or a sacrificial object, Slic3r will always prime this amount of material into the wipe tower to produce successive infill or sacrificial object extrusions reliably.",
    )
    filament_multitool_ramming: list[bool] = Field(
        default=[False],
        description="Perform ramming when using multitool printer (i.e. when the 'Single Extruder Multimaterial' in Printer Settings is unchecked). When checked, a small amount of filament is rapidly extruded on the wipe tower just before the toolchange. This option is only used when the wipe tower is enabled.",
    )
    filament_multitool_ramming_flow: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[10.0],
            description="Flow used for ramming the filament before the toolchange.",
        )
    )
    filament_multitool_ramming_volume: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[10.0],
            description="The volume to be rammed before the toolchange.",
        )
    )
    filament_notes: list[str] = Field(
        default=[""],
        description="You can put your notes regarding the filament here.",
    )
    filament_purge_multiplier: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[100.0],
        description="Purging volume on the wipe tower is determined by 'multimaterial_purging' in Printer Settings. This option allows to modify the volume on filament level. Note that the project can override this by setting project-specific values.",
    )
    filament_ramming_parameters: list[str] = Field(
        default=[
            "120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6"
        ],
        description="This string is edited by RammingDialog and contains ramming specific parameters.",
    )
    filament_retract_before_travel: list[(float) | None] = Field(
        default=[2.0],
        description="Retraction is not triggered when travel moves are shorter than this length.",
    )
    filament_retract_before_wipe: list[(float) | None] = Field(
        default=[0.0],
        description="With bowden extruders, it may be wise to do some amount of quick retract before doing the wipe movement.",
    )
    filament_retract_layer_change: list[(bool) | None] = Field(
        default=[False],
        description="This flag enforces a retraction whenever a Z move is done.",
    )
    filament_retract_length: list[(float) | None] = Field(
        default=[2.0],
        description="When retraction is triggered, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
    )
    filament_retract_length_toolchange: list[(float) | None] = Field(
        default=[10.0],
        description="When retraction is triggered before changing tool, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
    )
    filament_retract_lift: list[(float) | None] = Field(
        default=[0.0], description="Lift height applied before travel."
    )
    filament_retract_lift_above: list[(float) | None] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place above the specified absolute Z. You can tune this setting for skipping lift on the first layers.",
    )
    filament_retract_lift_below: list[(float) | None] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place below the specified absolute Z. You can tune this setting for limiting lift to the first layers.",
    )
    filament_retract_restart_extra: list[(float) | None] = Field(
        default=[0.0],
        description="When the retraction is compensated after the travel move, the extruder will push this additional amount of filament. This setting is rarely needed.",
    )
    filament_retract_restart_extra_toolchange: list[(float) | None] = Field(
        default=[0.0],
        description="When the retraction is compensated after changing tool, the extruder will push this additional amount of filament.",
    )
    filament_retract_speed: list[(float) | None] = Field(
        default=[40.0],
        description="The speed for retractions (it only applies to the extruder motor).",
    )
    filament_seam_gap_distance: list[
        (
            float
            | Annotated[
                str,
                Field(
                    pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"
                ),
            ]
        )
        | None
    ] = Field(
        default=["15%"],
        description="The distance between the endpoints of a closed loop perimeter. Positive values will shorten and interrupt the loop slightly to reduce the seam. Negative values will extend the loop, causing the endpoints to overlap slightly. When percents are used, the distance is derived from the nozzle diameter. Set to zero to disable this feature.",
    )
    filament_settings_id: list[str] = Field(default=[""])
    filament_shrinkage_compensation_xy: list[
        Annotated[float, Field(ge=-10.0, le=10.0)]
    ] = Field(
        default=[0.0],
        description="Enter your filament shrinkage percentages for the X and Y axes here to apply scaling of the object to compensate for shrinkage in the X and Y axes. For example, if you measured 99mm instead of 100mm, enter 1%.",
    )
    filament_shrinkage_compensation_z: list[
        Annotated[float, Field(ge=-10.0, le=10.0)]
    ] = Field(
        default=[0.0],
        description="Enter your filament shrinkage percentages for the Z axis here to apply scaling of the object to compensate for shrinkage in the Z axis. For example, if you measured 99mm instead of 100mm, enter 1%.",
    )
    filament_soluble: list[bool] = Field(
        default=[False],
        description="Soluble material is most likely used for a soluble support.",
    )
    filament_spool_weight: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Enter weight of the empty filament spool. One may weigh a partially consumed filament spool before printing and one may compare the measured weight with the calculated weight of the filament with the spool to find out whether the amount of filament on the spool is sufficient to finish the print.",
    )
    filament_stamping_distance: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description='If set to nonzero value, filament is moved toward the nozzle between the individual cooling moves ("stamping"). This option configures how long this movement should be before the filament is retracted again.',
    )
    filament_stamping_loading_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(default=[20.0], description="Speed used for stamping.")
    )
    filament_toolchange_delay: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Time to wait after the filament is unloaded. May help to get reliable toolchanges with flexible materials that may need more time to shrink to original dimensions.",
    )
    filament_travel_lift_before_obstacle: list[(bool) | None] = Field(
        default=[False],
        description="If enabled, PrusaSlicer detects obstacles along the travel path and makes the slope steeper in case an obstacle might be hit during the initial phase of the travel.",
    )
    filament_travel_max_lift: list[(float) | None] = Field(
        default=[0.0],
        description="Maximum lift height of the ramping lift. It may not be reached if the next position is close to the old one.",
    )
    filament_travel_ramping_lift: list[(bool) | None] = Field(
        default=[False],
        description="Generates a ramping lift instead of lifting the extruder directly upwards. The travel is split into two phases: the ramp and the standard horizontal travel. This option helps reduce stringing.",
    )
    filament_travel_slope: list[(float) | None] = Field(
        default=[0.0],
        description="Slope of the ramp in the initial phase of the travel.",
    )
    filament_type: list[str] = Field(
        default=["PLA"],
        description="The filament material type for use in custom G-codes.",
    )
    filament_unload_time: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Time for the printer firmware (or the Multi Material Unit 2.0) to unload a filament during a tool change (when executing the T code). This time is added to the total print time by the G-code time estimator.",
    )
    filament_unloading_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[90.0],
        description="Speed used for unloading the filament on the wipe tower (does not affect  initial part of unloading just after ramming).",
    )
    filament_unloading_speed_start: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[100.0],
            description="Speed used for unloading the tip of the filament immediately after ramming.",
        )
    )
    filament_vendor: str = "(Unknown)"
    filament_wipe: list[(bool) | None] = Field(
        default=[False],
        description="This flag will move the nozzle while retracting to minimize the possible blob on leaky extruders.",
    )
    fill_angle: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=45.0,
        description="Default base angle for infill orientation. Cross-hatching will be applied to this. Bridges will be infilled using the best direction Slic3r can detect, so this setting does not affect them.",
    )
    fill_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=20.0,
        description="Density of internal infill, expressed in the range 0% - 100%.",
    )
    fill_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lightning",
        "line",
        "monotonic",
        "monotoniclines",
        "octagramspiral",
        "rectilinear",
        "stars",
        "supportcubic",
        "triangles",
        "zigzag",
    ] = Field(
        default="stars",
        description="Fill pattern for general low-density infill.",
    )
    first_layer_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for first layer. Set zero to disable acceleration control for first layer.",
    )
    first_layer_acceleration_over_raft: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for first layer of object above raft interface. Set zero to disable acceleration control for first layer of object above raft interface.",
    )
    first_layer_bed_temperature: list[
        Annotated[int, Field(ge=-2147483648.0, le=300.0)]
    ] = Field(
        default=[0],
        description="Heated build plate temperature for the first layer. Set this to zero to disable bed temperature control commands in the output.",
    )
    first_layer_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="200%",
        description="Set this to a non-zero value to set a manual extrusion width for first layer. You can use this to force fatter extrudates for better adhesion. If expressed as percentage (for example 120%) it will be computed over first layer height. If set to zero, it will use the default extrusion width.",
    )
    first_layer_height: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.35,
        description="When printing with very low layer heights, you might still want to print a thicker bottom layer to improve adhesion and tolerance for non perfect build plates.",
    )
    first_layer_infill_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description='If expressed as absolute value in mm/s, this speed will be applied to the solid infill print moves of the first layer. If expressed as a percentage (for example: 40%) it will be a percantage of the solid infill speed (for example: 40% of the solid infill speed). Note that 0 means that the "First layer speed" value will be used.',
    )
    first_layer_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=30.0,
        description="If expressed as absolute value in mm/s, this speed will be applied to all the print moves of the first layer, regardless of their type. If expressed as a percentage (for example: 40%) it will scale the default speeds.",
    )
    first_layer_speed_over_raft: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=30.0,
        description="If expressed as absolute value in mm/s, this speed will be applied to all the print moves of the first object layer above raft interface, regardless of their type. If expressed as a percentage (for example: 40%) it will scale the default speeds.",
    )
    first_layer_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = (
        Field(
            default=[200],
            description="Nozzle temperature for the first layer. If you want to control temperature manually during print, set this to zero to disable temperature control commands in the output G-code.",
        )
    )
    full_fan_speed_layer: list[Annotated[int, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[0],
            description='Fan speed will be ramped up linearly from zero at layer "disable_fan_first_layers" to maximum at layer "full_fan_speed_layer". "full_fan_speed_layer" will be ignored if lower than "disable_fan_first_layers", in which case the fan will be running at maximum allowed speed at layer "disable_fan_first_layers" + 1.',
        )
    )
    fuzzy_skin: Literal["all", "external", "none"] = Field(
        default="none", description="Fuzzy skin type."
    )
    fuzzy_skin_point_dist: Annotated[float, Field(ge=0.0)] = Field(
        default=0.8,
        description="Perimeters will be split into multiple segments by inserting Fuzzy skin points. Lowering the Fuzzy skin point distance will increase the number of randomly offset points on the perimeter wall.",
    )
    fuzzy_skin_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.3,
        description="The maximum distance that each skin point can be offset (both ways), measured perpendicular to the perimeter wall.",
    )
    gamma_correction: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=1.0,
        description="This will apply a gamma correction to the rasterized 2D polygons. A gamma value of zero means thresholding with the threshold in the middle. This behaviour eliminates antialiasing without losing holes in polygons.",
    )
    gap_fill_enabled: bool = Field(
        default=True,
        description="Enables filling of gaps between perimeters and between the inner most perimeters and infill.",
    )
    gap_fill_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=20.0,
        description="Speed for filling small gaps using short zigzag moves. Keep this reasonably low to avoid too much shaking and resonance issues. Set zero to disable gaps filling.",
    )
    gcode_comments: bool = Field(
        default=False,
        description="Enable this to get a commented G-code file, with each line explained by a descriptive text. If you print from SD card, the additional weight of the file could make your firmware slow down.",
    )
    gcode_flavor: Literal[
        "klipper",
        "mach3",
        "machinekit",
        "makerware",
        "marlin",
        "marlin2",
        "no-extrusion",
        "repetier",
        "reprap",
        "reprapfirmware",
        "sailfish",
        "smoothie",
        "teacup",
    ] = Field(
        default="reprap",
        description='Some G/M-code commands, including temperature control and others, are not universal. Set this option to your printer\'s firmware to get a compatible output. The "No extrusion" flavor prevents PrusaSlicer from exporting any extrusion value at all.',
    )
    gcode_label_objects: Literal["disabled", "firmware", "octoprint"] = Field(
        default="disabled",
        description="Selects whether labels should be exported at object boundaries and in what format.\nOctoPrint = comments to be consumed by OctoPrint CancelObject plugin.\nFirmware = firmware specific G-code (it will be chosen based on firmware flavor and it can end up to be empty).\n\nThis settings is NOT compatible with Single Extruder Multi Material setup and Wipe into Object / Wipe into Infill.",
    )
    gcode_resolution: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0125,
        description="Maximum deviation of exported G-code paths from their full resolution counterparts. Very high resolution G-code requires huge amount of RAM to slice and preview, also a 3D printer may stutter not being able to process a high resolution G-code in a timely manner. On the other hand, a low resolution G-code will produce a low poly effect and because the G-code reduction is performed at each layer independently, visible artifacts may be produced.",
    )
    gcode_substitutions: list[str] = Field(
        default=[],
        description="Find / replace patterns in G-code lines and substitute them.",
    )
    high_current_on_filament_swap: bool = Field(
        default=False,
        description="It may be beneficial to increase the extruder motor current during the filament exchange sequence to allow for rapid ramming feed rates and to overcome resistance when loading a filament with an ugly shaped tip.",
    )
    high_viscosity_tilt_time: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0, description="Time of the super slow tilt"
    )
    hollowing_closing_distance: Annotated[float, Field(ge=0.0, le=10.0)] = (
        Field(
            default=2.0,
            description="Hollowing is done in two steps: first, an imaginary interior is calculated deeper (offset plus the closing distance) in the object and then it's inflated back to the specified offset. A greater closing distance makes the interior more rounded. At zero, the interior will resemble the exterior the most.",
        )
    )
    hollowing_enable: bool = Field(
        default=False,
        description="Hollow out a model to have an empty interior",
    )
    hollowing_min_thickness: Annotated[float, Field(ge=1.0, le=10.0)] = Field(
        default=3.0, description="Minimum wall thickness of a hollowed model."
    )
    hollowing_quality: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.5,
        description="Performance vs accuracy of calculation. Lower values may produce unwanted artifacts.",
    )
    host_type: Literal[
        "astrobox",
        "duet",
        "flashair",
        "mks",
        "moonraker",
        "octoprint",
        "prusaconnect",
        "prusaconnectnew",
        "prusalink",
        "repetier",
    ] = Field(
        default="prusalink",
        description="Slic3r can upload G-code files to a printer host. This field must contain the kind of the host.",
    )
    idle_temperature: list[
        (Annotated[int, Field(ge=0.0, le=1500.0)]) | None
    ] = Field(
        default=[None],
        description="Nozzle temperature when the tool is currently not used in multi-tool setups.This is only used when 'Ooze prevention' is active in Print Settings.",
    )
    infill_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for infill. Set zero to disable acceleration control for infill.",
    )
    infill_anchor: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="600%",
        description="Connect an infill line to an internal perimeter with a short segment of an additional perimeter. If expressed as percentage (example: 15%) it is calculated over infill extrusion width. PrusaSlicer tries to connect two close infill lines to a short perimeter segment. If no such perimeter segment shorter than infill_anchor_max is found, the infill line is connected to a perimeter segment at just one side and the length of the perimeter segment taken is limited to this parameter, but no longer than anchor_length_max. Set this parameter to zero to disable anchoring perimeters connected to a single infill line.",
    )
    infill_anchor_max: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=50.0,
        description="Connect an infill line to an internal perimeter with a short segment of an additional perimeter. If expressed as percentage (example: 15%) it is calculated over infill extrusion width. PrusaSlicer tries to connect two close infill lines to a short perimeter segment. If no such perimeter segment shorter than this parameter is found, the infill line is connected to a perimeter segment at just one side and the length of the perimeter segment taken is limited to infill_anchor, but no longer than this parameter. Set this parameter to zero to disable anchoring.",
    )
    infill_every_layers: Annotated[int, Field(ge=1.0, le=2147483647.0)] = Field(
        default=1,
        description="This feature allows to combine infill and speed up your print by extruding thicker infill layers while preserving thin perimeters, thus accuracy.",
    )
    infill_extruder: Annotated[int, Field(ge=1.0, le=2147483647.0)] = Field(
        default=1, description="The extruder to use when printing infill."
    )
    infill_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for infill. If left zero, default extrusion width will be used if set, otherwise 1.125 x nozzle diameter will be used. You may want to use fatter extrudates to speed up the infill and make your parts stronger. If expressed as percentage (for example 90%) it will be computed over layer height.",
    )
    infill_first: bool = Field(
        default=False,
        description="This option will switch the print order of perimeters and infill, making the latter first.",
    )
    infill_overlap: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="25%",
        description="This setting applies an additional overlap between infill and perimeters for better bonding. Theoretically this shouldn't be needed, but backlash might cause gaps. If expressed as percentage (example: 15%) it is calculated over perimeter extrusion width.",
    )
    infill_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=80.0,
        description="Speed for printing the internal fill. Set to zero for auto.",
    )
    inherits: str = Field(
        default="",
        description="Name of the profile, from which this profile inherits.",
    )
    inherits_cummulative: list[str] = Field(default=[])
    initial_exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0, description="Initial exposure time"
    )
    initial_layer_height: Annotated[float, Field(ge=0.0)] = Field(
        default=0.3, description="Initial layer height"
    )
    interface_shells: bool = Field(
        default=False,
        description="Force the generation of solid shells between adjacent materials/volumes. Useful for multi-extruder prints with translucent materials or manual soluble support material.",
    )
    interlocking_beam: bool = Field(
        default=False,
        description="Generate interlocking beam structure at the locations where different filaments touch. This improves the adhesion between filaments, especially models printed in different materials.",
    )
    interlocking_beam_layer_count: Annotated[
        int, Field(ge=1.0, le=2147483647.0)
    ] = Field(
        default=2,
        description="The height of the beams of the interlocking structure, measured in number of layers. Less layers is stronger, but more prone to defects.",
    )
    interlocking_beam_width: Annotated[float, Field(ge=0.10000000149011612)] = (
        Field(
            default=0.8,
            description="The width of the interlocking structure beams.",
        )
    )
    interlocking_boundary_avoidance: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=2,
        description="The distance from the outside of a model where interlocking structures will not be generated, measured in cells.",
    )
    interlocking_depth: Annotated[int, Field(ge=1.0, le=2147483647.0)] = Field(
        default=2,
        description="The distance from the boundary between filaments to generate interlocking structure, measured in cells. Too few cells will result in poor adhesion.",
    )
    interlocking_orientation: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=22.5, description="Orientation of interlocking beams."
    )
    ironing: bool = Field(
        default=False,
        description="Enable ironing of the top layers with the hot print head for smooth surface",
    )
    ironing_flowrate: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0,
        description="Percent of a flow rate relative to object's normal layer height.",
    )
    ironing_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.1, description="Distance between ironing lines"
    )
    ironing_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0, description="Ironing"
    )
    ironing_type: Literal["solid", "top", "topmost"] = Field(
        default="top", description="Ironing Type"
    )
    layer_gcode: str = Field(
        default="",
        description="This custom code is inserted at every layer change, right after the Z move and before the extruder moves to the first layer point. Note that you can use placeholder variables for all Slic3r settings as well as [layer_num] and [layer_z].",
    )
    layer_height: Annotated[float, Field(ge=0.0)] = Field(
        default=0.3,
        description="This setting controls the height (and thus the total number) of the slices/layers. Thinner layers give better accuracy but take more time to print.",
    )
    machine_limits_usage: Literal[
        "emit_to_gcode", "ignore", "time_estimate_only"
    ] = Field(
        default="time_estimate_only",
        description="How to apply the Machine Limits",
    )
    machine_max_acceleration_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10000.0, 5000.0],
        description="Maximum acceleration of the E axis",
    )
    machine_max_acceleration_extruding: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[1500.0, 1250.0],
        description="Maximum acceleration when extruding",
    )
    machine_max_acceleration_retracting: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[1500.0, 1250.0],
        description="Maximum acceleration when retracting.\n\nNot used for RepRapFirmware, which does not support it.",
    )
    machine_max_acceleration_travel: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[1500.0, 1250.0],
            description="Maximum acceleration for travel moves.",
        )
    )
    machine_max_acceleration_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[9000.0, 1000.0],
        description="Maximum acceleration of the X axis",
    )
    machine_max_acceleration_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[9000.0, 1000.0],
        description="Maximum acceleration of the Y axis",
    )
    machine_max_acceleration_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum acceleration of the Z axis"
    )
    machine_max_feedrate_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[120.0, 120.0], description="Maximum feedrate of the E axis"
    )
    machine_max_feedrate_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum feedrate of the X axis"
    )
    machine_max_feedrate_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum feedrate of the Y axis"
    )
    machine_max_feedrate_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[12.0, 12.0], description="Maximum feedrate of the Z axis"
    )
    machine_max_jerk_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[2.5, 2.5], description="Maximum jerk of the E axis"
    )
    machine_max_jerk_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0, 10.0], description="Maximum jerk of the X axis"
    )
    machine_max_jerk_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0, 10.0], description="Maximum jerk of the Y axis"
    )
    machine_max_jerk_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.2, 0.4], description="Maximum jerk of the Z axis"
    )
    machine_max_junction_deviation: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[0.0, 0.0],
            description="Maximum Junction Deviation (M205 J; applies only if JD > 0 on Marlin).\nWhen enabled, PrusaSlicer uses it for time estimates and G-code Viewer speeds instead of Jerk.",
        )
    )
    machine_min_extruding_rate: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0, 0.0],
        description="Minimum feedrate when extruding (M205 S)",
    )
    machine_min_travel_rate: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0, 0.0], description="Minimum travel feedrate (M205 T)"
    )
    material_colour: str = Field(
        default="#29B2B2",
        description="This is only used in the Slic3r interface as a visual help.",
    )
    material_correction: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0, 1.0, 1.0], description="Correction for expansion"
    )
    material_correction_x: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Correction for expansion in X axis"
    )
    material_correction_y: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Correction for expansion in Y axis"
    )
    material_correction_z: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Correction for expansion in Z axis"
    )
    material_density: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Density"
    )
    material_notes: str = Field(
        default="",
        description="You can put your notes regarding the SLA print material here.",
    )
    material_ow_absolute_correction: (float) | None = Field(
        default=0.0,
        description="Will inflate or deflate the sliced 2D polygons according to the sign of the correction.",
    )
    material_ow_branchingsupport_critical_angle: (
        (Annotated[float, Field(ge=0.0, le=90.0)]) | None
    ) = Field(
        default=45.0,
        description="The default angle for connecting support sticks and junctions.",
    )
    material_ow_branchingsupport_head_front_diameter: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=0.4, description="Diameter of the pointing side of the head"
    )
    material_ow_branchingsupport_head_penetration: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=0.2,
        description="How much the pinhead has to penetrate the model surface",
    )
    material_ow_branchingsupport_head_width: (
        (Annotated[float, Field(ge=0.0, le=20.0)]) | None
    ) = Field(
        default=1.0,
        description="Width from the back sphere center to the front sphere center",
    )
    material_ow_branchingsupport_max_bridge_length: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(default=5.0, description="The max length of a bridge")
    material_ow_branchingsupport_max_bridges_on_pillar: (
        (Annotated[int, Field(ge=0.0, le=50.0)]) | None
    ) = Field(
        default=2,
        description="Maximum number of bridges that can be placed on a pillar. Bridges hold support point pinheads and connect to pillars as small branches.",
    )
    material_ow_branchingsupport_max_pillar_link_distance: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=10.0,
        description="The max distance of two pillars to get linked with each other. A zero value will prohibit pillar cascading.",
    )
    material_ow_branchingsupport_pillar_diameter: (
        (Annotated[float, Field(ge=0.0, le=15.0)]) | None
    ) = Field(default=1.0, description="Diameter in mm of the support pillars")
    material_ow_branchingsupport_small_pillar_diameter_percent: (
        (Annotated[float, Field(ge=1.0, le=100.0)]) | None
    ) = Field(
        default=50.0,
        description="The percentage of smaller pillars compared to the normal pillar diameter which are used in problematic areas where a normal pilla cannot fit.",
    )
    material_ow_elefant_foot_compensation: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=0.0,
        description="The first layer will be shrunk in the XY plane by the configured value to compensate for the 1st layer squish aka an Elephant Foot effect.",
    )
    material_ow_faded_layers: (
        (Annotated[int, Field(ge=3.0, le=20.0)]) | None
    ) = Field(
        default=10,
        description="Number of the layers needed for the exposure time fade from initial exposure time to the exposure time",
    )
    material_ow_pad_wall_slope: (
        (Annotated[float, Field(ge=45.0, le=90.0)]) | None
    ) = Field(
        default=90.0,
        description="The slope of the pad wall relative to the bed plane. 90 degrees means straight walls.",
    )
    material_ow_support_critical_angle: (
        (Annotated[float, Field(ge=0.0, le=90.0)]) | None
    ) = Field(
        default=45.0,
        description="The default angle for connecting support sticks and junctions.",
    )
    material_ow_support_head_front_diameter: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=0.4, description="Diameter of the pointing side of the head"
    )
    material_ow_support_head_penetration: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=0.2,
        description="How much the pinhead has to penetrate the model surface",
    )
    material_ow_support_head_width: (
        (Annotated[float, Field(ge=0.0, le=20.0)]) | None
    ) = Field(
        default=1.0,
        description="Width from the back sphere center to the front sphere center",
    )
    material_ow_support_max_bridge_length: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(default=15.0, description="The max length of a bridge")
    material_ow_support_max_bridges_on_pillar: (
        (Annotated[int, Field(ge=0.0, le=50.0)]) | None
    ) = Field(
        default=3,
        description="Maximum number of bridges that can be placed on a pillar. Bridges hold support point pinheads and connect to pillars as small branches.",
    )
    material_ow_support_max_pillar_link_distance: (
        (Annotated[float, Field(ge=0.0)]) | None
    ) = Field(
        default=10.0,
        description="The max distance of two pillars to get linked with each other. A zero value will prohibit pillar cascading.",
    )
    material_ow_support_pillar_diameter: (
        (Annotated[float, Field(ge=0.0, le=15.0)]) | None
    ) = Field(default=1.0, description="Diameter in mm of the support pillars")
    material_ow_support_points_density_relative: (
        (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None
    ) = Field(
        default=100,
        description="This is a relative measure of support points density.",
    )
    material_ow_support_small_pillar_diameter_percent: (
        (Annotated[float, Field(ge=1.0, le=100.0)]) | None
    ) = Field(
        default=50.0,
        description="The percentage of smaller pillars compared to the normal pillar diameter which are used in problematic areas where a normal pilla cannot fit.",
    )
    material_print_speed: Literal["fast", "high_viscosity", "slow"] = Field(
        default="fast",
        description="A slower printing profile might be necessary when using materials with higher viscosity or with some hollowed parts. It slows down the tilt movement and adds a delay before exposure.",
    )
    material_type: str = Field(default="Tough", description="SLA material type")
    material_uuid: str = ""
    material_vendor: str = "(Unknown)"
    max_exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=100.0, description="Maximum exposure time"
    )
    max_fan_speed: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[100],
        description="This setting represents the maximum speed of your fan.",
    )
    max_initial_exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=150.0, description="Maximum initial exposure time"
    )
    max_layer_height: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="This is the highest printable layer height for this extruder, used to cap the variable layer height and support layer height. Maximum recommended layer height is 75% of the extrusion width to achieve reasonable inter-layer adhesion. If set to 0, layer height is limited to 75% of the nozzle diameter.",
    )
    max_print_height: Annotated[float, Field(ge=0.0, le=1200.0)] = Field(
        default=200.0,
        description="Set this to the maximum height that can be reached by your extruder while printing.",
    )
    max_print_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=80.0,
        description="When setting other speed settings to 0 Slic3r will autocalculate the optimal speed in order to keep constant extruder pressure. This experimental setting is used to set the highest print speed you want to allow.",
    )
    max_volumetric_extrusion_rate_slope_negative: Annotated[
        float, Field(ge=0.0)
    ] = Field(
        default=0.0,
        description="This experimental setting is used to limit the speed of change in extrusion rate for a transition from higher speed to lower speed. A value of 1.8 mm³/s² ensures, that a change from the extrusion rate of 5.4 mm³/s (0.45 mm extrusion width, 0.2 mm extrusion height, feedrate 60 mm/s) to 1.8 mm³/s (feedrate 20 mm/s) will take at least 2 seconds.",
    )
    max_volumetric_extrusion_rate_slope_positive: Annotated[
        float, Field(ge=0.0)
    ] = Field(
        default=0.0,
        description="This experimental setting is used to limit the speed of change in extrusion rate for a transition from lower speed to higher speed. A value of 1.8 mm³/s² ensures, that a change from the extrusion rate of 1.8 mm³/s (0.45 mm extrusion width, 0.2 mm extrusion height, feedrate 20 mm/s) to 5.4 mm³/s (feedrate 60 mm/s) will take at least 2 seconds.",
    )
    max_volumetric_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This experimental setting is used to set the maximum volumetric speed your extruder supports.",
    )
    min_bead_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="85%",
        description="Width of the perimeter that will replace thin features (according to the Minimum feature size) of the model. If the Minimum perimeter width is thinner than the thickness of the feature, the perimeter will become as thick as the feature itself. If expressed as a percentage (for example 85%), it will be computed based on the nozzle diameter.",
    )
    min_exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="Minimum exposure time"
    )
    min_fan_speed: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[35],
        description="This setting represents the minimum PWM your fan needs to work.",
    )
    min_feature_size: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="25%",
        description="Minimum thickness of thin features. Model features that are thinner than this value will not be printed, while features thicker than the Minimum feature size will be widened to the Minimum perimeter width. If expressed as a percentage (for example 25%), it will be computed based on the nozzle diameter.",
    )
    min_initial_exposure_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="Minimum initial exposure time"
    )
    min_layer_height: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.07],
        description="This is the lowest printable layer height for this extruder and limits the resolution for variable layer height. Typical values are between 0.05 mm and 0.1 mm.",
    )
    min_print_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0],
        description="Slic3r will not scale speed down below this speed.",
    )
    min_skirt_length: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Generate no less than the number of skirt loops required to consume the specified amount of filament on the bottom layer. For multi-extruder machines, this minimum applies to each extruder.",
    )
    mmu_segmented_region_interlocking_depth: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=0.0,
            description='Interlocking depth of a segmented region. It will be ignored if "mmu_segmented_region_max_width" is zero or if "mmu_segmented_region_interlocking_depth"is bigger then "mmu_segmented_region_max_width". Zero disables this feature.',
        )
    )
    mmu_segmented_region_max_width: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Maximum width of a segmented region. Zero disables this feature.",
    )
    multimaterial_purging: float = Field(
        default=140.0,
        description="Determines purging volume on the wipe tower. This can be modified in Filament Settings ('filament_purge_multiplier') or overridden using project-specific settings.",
    )
    notes: str = Field(
        default="",
        description="You can put here your personal notes. This text will be added to the G-code header comments.",
    )
    nozzle_diameter: list[float] = Field(
        default=[0.4],
        description="This is the diameter of your extruder nozzle (for example: 0.5, 0.35 etc.)",
    )
    nozzle_high_flow: list[bool] = Field(
        default=[False],
        description="High flow nozzles allow higher print speeds.",
    )
    only_one_perimeter_first_layer: bool = Field(
        default=False, description="Use only one perimeter on the first layer."
    )
    only_retract_when_crossing_perimeters: bool = Field(
        default=False,
        description="Disables retraction when the travel path does not exceed the upper layer's perimeters (and thus any ooze will be probably invisible).",
    )
    ooze_prevention: bool = Field(
        default=False,
        description="This option will drop the temperature of the inactive extruders to prevent oozing.",
    )
    output_filename_format: str = Field(
        default="[input_filename_base].gcode",
        description="You can use all configuration options as variables inside this template. For example: [layer_height], [fill_density] etc. You can also use [timestamp], [year], [month], [day], [hour], [minute], [second], [version], [input_filename_base], [default_output_extension].",
    )
    over_bridge_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Speed for printing solid infill above bridges. Set to 0 to use solid infill speed. If set as percentage, the speed is calculated over solid infill speed. ",
    )
    overhang_fan_speed_0: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[0],
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Fan speeds for overhang sizes in between are calculated via linear interpolation.",
    )
    overhang_fan_speed_1: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[0],
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Fan speeds for overhang sizes in between are calculated via linear interpolation.",
    )
    overhang_fan_speed_2: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[0],
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Fan speeds for overhang sizes in between are calculated via linear interpolation.",
    )
    overhang_fan_speed_3: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[0],
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Fan speeds for overhang sizes in between are calculated via linear interpolation.",
    )
    overhang_speed_0: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=15.0,
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Speeds for overhang sizes in between are calculated via linear interpolation. If set as percentage, the speed is calculated over the external perimeter speed. Note that the speeds generated to gcode will never exceed the max volumetric speed value.",
    )
    overhang_speed_1: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=15.0,
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Speeds for overhang sizes in between are calculated via linear interpolation. If set as percentage, the speed is calculated over the external perimeter speed. Note that the speeds generated to gcode will never exceed the max volumetric speed value.",
    )
    overhang_speed_2: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=20.0,
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Speeds for overhang sizes in between are calculated via linear interpolation. If set as percentage, the speed is calculated over the external perimeter speed. Note that the speeds generated to gcode will never exceed the max volumetric speed value.",
    )
    overhang_speed_3: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=25.0,
        description="Overhang size is expressed as a percentage of overlap of the extrusion with the previous layer: 100% would be full overlap (no overhang), while 0% represents full overhang (floating extrusion, bridge). Speeds for overhang sizes in between are calculated via linear interpolation. If set as percentage, the speed is calculated over the external perimeter speed. Note that the speeds generated to gcode will never exceed the max volumetric speed value.",
    )
    overhangs: bool = Field(
        default=True,
        description="Experimental option to adjust flow for overhangs (bridge flow will be used), to apply bridge speed to them and enable fan.",
    )
    pad_around_object: bool = Field(
        default=False,
        description="Create pad around object and ignore the support elevation",
    )
    pad_around_object_everywhere: bool = Field(
        default=False, description="Force pad around object everywhere"
    )
    pad_brim_size: Annotated[float, Field(ge=0.0, le=30.0)] = Field(
        default=1.6,
        description="How far should the pad extend around the contained geometry",
    )
    pad_enable: bool = Field(
        default=True, description="Add a pad underneath the supported model"
    )
    pad_max_merge_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=50.0,
        description="Some objects can get along with a few smaller pads instead of a single big one. This parameter defines how far the center of two smaller pads should be. If theyare closer, they will get merged into one pad.",
    )
    pad_object_connector_penetration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.3,
        description="How much should the tiny connectors penetrate into the model body.",
    )
    pad_object_connector_stride: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0,
        description="Distance between two connector sticks which connect the object and the generated pad.",
    )
    pad_object_connector_width: Annotated[float, Field(ge=0.0)] = Field(
        default=0.5,
        description="Width of the connector sticks which connect the object and the generated pad.",
    )
    pad_object_gap: Annotated[float, Field(ge=0.0, le=10.0)] = Field(
        default=1.0,
        description="The gap between the object bottom and the generated pad in zero elevation mode.",
    )
    pad_wall_height: Annotated[float, Field(ge=0.0, le=30.0)] = Field(
        default=0.0,
        description="Defines the pad cavity depth. Set to zero to disable the cavity. Be careful when enabling this feature, as some resins may produce an extreme suction effect inside the cavity, which makes peeling the print off the vat foil difficult.",
    )
    pad_wall_slope: Annotated[float, Field(ge=45.0, le=90.0)] = Field(
        default=90.0,
        description="The slope of the pad wall relative to the bed plane. 90 degrees means straight walls.",
    )
    pad_wall_thickness: Annotated[float, Field(ge=0.0, le=30.0)] = Field(
        default=2.0,
        description="The thickness of the pad and its optional cavity walls.",
    )
    parking_pos_retraction: Annotated[float, Field(ge=0.0)] = Field(
        default=92.0,
        description="Distance of the extruder tip from the position where the filament is parked when unloaded. This should match the value in printer firmware.",
    )
    pause_print_gcode: str = Field(
        default="M601",
        description="This G-code will be used as a code for the pause print",
    )
    perimeter_acceleration: float = Field(
        default=0.0,
        description="This is the acceleration your printer will use for perimeters. Set zero to disable acceleration control for perimeters.",
    )
    perimeter_extruder: Annotated[int, Field(ge=1.0, le=2147483647.0)] = Field(
        default=1,
        description="The extruder to use when printing perimeters and brim. First extruder is 1.",
    )
    perimeter_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for perimeters. You may want to use thinner extrudates to get more accurate surfaces. If left zero, default extrusion width will be used if set, otherwise 1.125 x nozzle diameter will be used. If expressed as percentage (for example 200%) it will be computed over layer height.",
    )
    perimeter_generator: Literal["arachne", "classic"] = Field(
        default="arachne",
        description="Classic perimeter generator produces perimeters with constant extrusion width and for very thin areas is used gap-fill. Arachne engine produces perimeters with variable extrusion width. This setting also affects the Concentric infill.",
    )
    perimeter_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=60.0,
        description="Speed for perimeters (contours, aka vertical shells). Set to zero for auto.",
    )
    perimeters: Annotated[int, Field(ge=0.0, le=10000.0)] = Field(
        default=3,
        description="This option sets the number of perimeters to generate for each layer. Note that Slic3r may increase this number automatically when it detects sloping surfaces which benefit from a higher number of perimeters if the Extra Perimeters option is enabled.",
    )
    physical_printer_settings_id: str = ""
    post_process: list[str] = Field(
        default=[],
        description="If you want to process the output G-code through custom scripts, just list their absolute paths here. Separate multiple scripts with a semicolon. Scripts will be passed the absolute path to the G-code file as the first argument, and they can access the Slic3r config settings by reading environment variables.",
    )
    prefer_clockwise_movements: bool = Field(
        default=False,
        description="This setting makes the printer print loops clockwise instead of counterclockwise.",
    )
    preset_name: str = ""
    preset_names: list[str] = Field(
        default=[],
        description="Names of presets related to the physical printer",
    )
    print_host: str = Field(
        default="",
        description="Slic3r can upload G-code files to a printer host. This field should contain the hostname, IP address or URL of the printer host instance. Print host behind HAProxy with basic auth enabled can be accessed by putting the user name and password into the URL in the following format: https://username:password@your-octopi-address/",
    )
    print_settings_id: str = ""
    printer_model: str = Field(default="", description="Type of the printer.")
    printer_notes: str = Field(
        default="",
        description="You can put your notes regarding the printer here.",
    )
    printer_settings_id: str = ""
    printer_technology: Literal["FFF", "SLA"] = Field(
        default="FFF", description="Printer technology"
    )
    printer_variant: str = Field(
        default="",
        description="Name of the printer variant. For example, the printer variants may be differentiated by a nozzle diameter.",
    )
    printer_vendor: str = Field(
        default="", description="Name of the printer vendor."
    )
    printhost_apikey: str = Field(
        default="",
        description="Slic3r can upload G-code files to a printer host. This field should contain the API Key or the password required for authentication.",
    )
    printhost_authorization_type: Literal["key", "user"] = "key"
    printhost_cafile: str = Field(
        default="",
        description="Custom CA certificate file can be specified for HTTPS OctoPrint connections, in crt/pem format. If left blank, the default OS CA certificate repository is used.",
    )
    printhost_password: str = ""
    printhost_port: str = Field(default="", description="Name of the printer")
    printhost_ssl_ignore_revoke: bool = Field(
        default=False,
        description="Ignore HTTPS certificate revocation checks in case of missing or offline distribution points. One may want to enable this option for self signed certificates if connection fails.",
    )
    printhost_user: str = ""
    printing_temperature: (Annotated[int, Field(ge=18.0, le=60.0)]) | None = (
        Field(
            default=None,
            description="This value sets the target printing temperature. The printer will wait for the resin to reach this stable temperature before starting and will maintain it throughout the print. When disabled, the printer ignores the resin's current temperature and begins printing immediately.",
        )
    )
    profile_vendor: str = Field(
        default="", description="Name of profile vendor"
    )
    profile_version: str = Field(default="", description="Version of profile")
    raft_contact_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=0.1,
        description="The vertical distance between object and raft. Ignored for soluble interface.",
    )
    raft_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=1.5,
        description="Expansion of the raft in XY plane for better stability.",
    )
    raft_first_layer_density: Annotated[float, Field(ge=10.0, le=100.0)] = (
        Field(
            default=90.0,
            description="Density of the first raft or support layer.",
        )
    )
    raft_first_layer_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=3.0,
        description="Expansion of the first raft or support layer to improve adhesion to print bed.",
    )
    raft_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description="The object will be raised by this number of layers, and support material will be generated under it.",
    )
    relative_correction: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0, 1.0], description="Printer scaling correction"
    )
    relative_correction_x: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Printer scaling correction in X axis"
    )
    relative_correction_y: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Printer scaling correction in Y axis"
    )
    relative_correction_z: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="Printer scaling correction in Z axis"
    )
    remaining_times: bool = Field(
        default=False,
        description="Emit M73 P[percent printed] R[remaining time in minutes] at 1 minute intervals into the G-code to let the firmware show accurate remaining time. As of now only the Prusa i3 MK3 firmware recognizes M73. Also the i3 MK3 firmware supports M73 Qxx Sxx for the silent mode.",
    )
    resolution: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Minimum detail resolution, used to simplify the input file for speeding up the slicing job and reducing memory usage. High-resolution models often carry more detail than printers can render. Set to zero to disable any simplification and use full resolution from input.",
    )
    retract_before_travel: list[float] = Field(
        default=[2.0],
        description="Retraction is not triggered when travel moves are shorter than this length.",
    )
    retract_before_wipe: list[float] = Field(
        default=[0.0],
        description="With bowden extruders, it may be wise to do some amount of quick retract before doing the wipe movement.",
    )
    retract_layer_change: list[bool] = Field(
        default=[False],
        description="This flag enforces a retraction whenever a Z move is done.",
    )
    retract_length: list[float] = Field(
        default=[2.0],
        description="When retraction is triggered, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
    )
    retract_length_toolchange: list[float] = Field(
        default=[10.0],
        description="When retraction is triggered before changing tool, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
    )
    retract_lift: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0], description="Lift height applied before travel."
    )
    retract_lift_above: list[float] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place above the specified absolute Z. You can tune this setting for skipping lift on the first layers.",
    )
    retract_lift_below: list[float] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place below the specified absolute Z. You can tune this setting for limiting lift to the first layers.",
    )
    retract_restart_extra: list[float] = Field(
        default=[0.0],
        description="When the retraction is compensated after the travel move, the extruder will push this additional amount of filament. This setting is rarely needed.",
    )
    retract_restart_extra_toolchange: list[float] = Field(
        default=[0.0],
        description="When the retraction is compensated after changing tool, the extruder will push this additional amount of filament.",
    )
    retract_speed: list[float] = Field(
        default=[40.0],
        description="The speed for retractions (it only applies to the extruder motor).",
    )
    scarf_seam_entire_loop: bool = Field(
        default=False,
        description="Extend the scarf around entire length of the perimeter.",
    )
    scarf_seam_length: Annotated[float, Field(ge=0.0)] = Field(
        default=20.0, description="Length of the scarf joint."
    )
    scarf_seam_max_segment_length: Annotated[
        float, Field(ge=0.15000000596046448)
    ] = Field(
        default=1.0, description="Maximum length of any scarf joint segment."
    )
    scarf_seam_on_inner_perimeters: bool = Field(
        default=False, description="Use scarf joint on inner perimeters."
    )
    scarf_seam_only_on_smooth: bool = Field(
        default=True,
        description="Only use the scarf joint when the perimeter is smooth.",
    )
    scarf_seam_placement: Literal["contours", "everywhere", "nowhere"] = Field(
        default="nowhere", description="Where to place scarf joint seam."
    )
    scarf_seam_start_height: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.0,
        description="Start height of the scarf joint specified as fraction of the current layer height.",
    )
    seam_gap_distance: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="15%",
        description="The distance between the endpoints of a closed loop perimeter. Positive values will shorten and interrupt the loop slightly to reduce the seam. Negative values will extend the loop, causing the endpoints to overlap slightly. When percents are used, the distance is derived from the nozzle diameter. Set to zero to disable this feature.",
    )
    seam_position: Literal["aligned", "nearest", "random", "rear"] = Field(
        default="aligned", description="Position of perimeters starting points."
    )
    silent_mode: bool = Field(
        default=True, description="The firmware supports stealth mode"
    )
    single_extruder_multi_material: bool = Field(
        default=False,
        description="The printer multiplexes filaments into a single hot end.",
    )
    single_extruder_multi_material_priming: bool = Field(
        default=True,
        description="If enabled, all printing extruders will be primed at the front edge of the print bed at the start of the print.",
    )
    skirt_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=6.0,
        description="Distance between skirt and brim (when draft shield is not used) or objects.",
    )
    skirt_height: Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)] = (
        Field(default=1, description="Height of skirt expressed in layers.")
    )
    skirts: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=1,
        description="Number of loops for the skirt. If the Minimum Extrusion Length option is set, the number of loops might be greater than the one configured here. Set this to zero to disable skirt completely.",
    )
    sla_archive_format: str = "SL1"
    sla_material_settings_id: str = ""
    sla_output_precision: Annotated[float, Field(ge=9.999999974752427e-07)] = (
        Field(default=0.001, description="Minimum resolution in nanometers")
    )
    sla_print_settings_id: str = ""
    slice_closing_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=0.049,
        description="Cracks smaller than 2x gap closing radius are being filled during the triangle mesh slicing. The gap closing operation may reduce the final print resolution, therefore it is advisable to keep the value reasonably low.",
    )
    slicing_mode: Literal["close_holes", "even_odd", "regular"] = Field(
        default="regular",
        description='Use "Even-odd" for 3DLabPrint airplane models. Use "Close holes" to close all holes in the model.',
    )
    slow_tilt_time: Annotated[float, Field(ge=0.0)] = Field(
        default=8.0, description="Time of the slow tilt"
    )
    slowdown_below_layer_time: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[5],
        description="If layer print time is estimated below this number of seconds, print moves speed will be scaled down to extend duration to this value.",
    )
    small_perimeter_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=15.0,
        description="This separate setting will affect the speed of perimeters having radius <= 6.5mm (usually holes). If expressed as percentage (for example: 80%) it will be calculated on the perimeters speed setting above. Set to zero for auto.",
    )
    solid_infill_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for solid infill. Set zero to use the value for infill.",
    )
    solid_infill_below_area: Annotated[float, Field(ge=0.0)] = Field(
        default=70.0,
        description="Force solid infill for regions having a smaller area than the specified threshold.",
    )
    solid_infill_every_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description="This feature allows to force a solid layer every given number of layers. Zero to disable. You can set this to any value (for example 9999); Slic3r will automatically choose the maximum possible number of layers to combine according to nozzle diameter and layer height.",
    )
    solid_infill_extruder: Annotated[int, Field(ge=1.0, le=2147483647.0)] = (
        Field(
            default=1,
            description="The extruder to use when printing solid infill.",
        )
    )
    solid_infill_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for infill for solid surfaces. If left zero, default extrusion width will be used if set, otherwise 1.125 x nozzle diameter will be used. If expressed as percentage (for example 90%) it will be computed over layer height.",
    )
    solid_infill_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=20.0,
        description="Speed for printing solid regions (top/bottom/internal horizontal shells). This can be expressed as a percentage (for example: 80%) over the default infill speed above. Set to zero for auto.",
    )
    solid_layers: (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None = (
        Field(
            default=None,
            description="Number of solid layers to generate on top and bottom surfaces.",
        )
    )
    solid_min_thickness: (Annotated[float, Field(ge=0.0)]) | None = Field(
        default=None, description="Minimum thickness of a top / bottom shell"
    )
    spiral_vase: bool = Field(
        default=False,
        description="This feature will raise Z gradually while printing a single-walled object in order to remove any visible seam. This option requires a single perimeter, no infill, no top solid layers and no support material. You can still set any number of bottom solid layers as well as skirt/brim loops. It won't work when printing more than one single object.",
    )
    staggered_inner_seams: bool = Field(
        default=False,
        description="This option causes the inner seams to be shifted backwards based on their depth, forming a zigzag pattern.",
    )
    standby_temperature_delta: Annotated[int, Field(ge=-1500.0, le=1500.0)] = (
        Field(
            default=-5,
            description="Temperature difference to be applied when an extruder is not active. The value is not used when 'idle_temperature' in filament settings is defined.",
        )
    )
    start_filament_gcode: list[str] = Field(
        default=["; Filament gcode\n"],
        description='This start procedure is inserted at the beginning, after any printer start gcode (and after any toolchange to this filament in case of multi-material printers). This is used to override settings for a specific filament. If PrusaSlicer detects M104, M109, M140 or M190 in your custom codes, such commands will not be prepended automatically so you\'re free to customize the order of heating commands and other custom actions. Note that you can use placeholder variables for all PrusaSlicer settings, so you can put a "M109 S[first_layer_temperature]" command wherever you want. If you have multiple extruders, the gcode is processed in extruder order.',
    )
    start_gcode: str = Field(
        default="G28 ; home all axes\nG1 Z5 F5000 ; lift nozzle\n",
        description="This start procedure is inserted at the beginning, possibly prepended by temperature-changing commands. See 'autoemit_temperature_commands'.",
    )
    support_base_diameter: Annotated[float, Field(ge=0.0, le=30.0)] = Field(
        default=4.0, description="Diameter in mm of the pillar base"
    )
    support_base_height: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0, description="The height of the pillar base cone"
    )
    support_base_safety_distance: Annotated[float, Field(ge=0.0, le=10.0)] = (
        Field(
            default=1.0,
            description="The minimum distance of the pillar base from the model in mm. Makes sense in zero elevation mode where a gap according to this parameter is inserted between the model and the pad.",
        )
    )
    support_buildplate_only: bool = Field(
        default=False,
        description="Only create support if it lies on a build plate. Don't create support on a print.",
    )
    support_critical_angle: Annotated[float, Field(ge=0.0, le=90.0)] = Field(
        default=45.0,
        description="The default angle for connecting support sticks and junctions.",
    )
    support_enforcers_only: bool = Field(
        default=False,
        description="Only create support if it lies in a support enforcer.",
    )
    support_head_front_diameter: Annotated[float, Field(ge=0.0)] = Field(
        default=0.4, description="Diameter of the pointing side of the head"
    )
    support_head_penetration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="How much the pinhead has to penetrate the model surface",
    )
    support_head_width: Annotated[float, Field(ge=0.0, le=20.0)] = Field(
        default=1.0,
        description="Width from the back sphere center to the front sphere center",
    )
    support_material: bool = Field(
        default=False, description="Enable support material generation."
    )
    support_material_angle: Annotated[float, Field(ge=0.0, le=359.0)] = Field(
        default=0.0,
        description="Use this setting to rotate the support material pattern on the horizontal plane.",
    )
    support_material_auto: bool = Field(
        default=True,
        description='If checked, supports will be generated automatically based on the overhang threshold value. If unchecked, supports will be generated inside the "Support Enforcer" volumes only.',
    )
    support_material_bottom_contact_distance: float = Field(
        default=0.0,
        description="The vertical distance between the object top surface and the support material interface. If set to zero, support_material_contact_distance will be used for both top and bottom contact Z distances.",
    )
    support_material_bottom_interface_layers: Annotated[
        int, Field(ge=-1.0, le=2147483647.0)
    ] = Field(
        default=-1,
        description="Number of interface layers to insert between the object(s) and support material. Set to -1 to use support_material_interface_layers",
    )
    support_material_buildplate_only: bool = Field(
        default=False,
        description="Only create support if it lies on a build plate. Don't create support on a print.",
    )
    support_material_closing_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=2.0,
        description="For snug supports, the support regions will be merged using morphological closing operation. Gaps smaller than the closing radius will be filled in.",
    )
    support_material_contact_distance: float = Field(
        default=0.2,
        description="The vertical distance between object and support material interface. Setting this to 0 will also prevent Slic3r from using bridge flow and speed for the first object layer.",
    )
    support_material_enforce_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description="Generate support material for the specified number of layers counting from bottom, regardless of whether normal support material is enabled or not and regardless of any angle threshold. This is useful for getting more adhesion of objects having a very thin or poor footprint on the build plate.",
    )
    support_material_extruder: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=1,
        description="The extruder to use when printing support material, raft and skirt (1+, 0 to use the current extruder to minimize tool changes).",
    )
    support_material_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for support material. If left zero, default extrusion width will be used if set, otherwise nozzle diameter will be used. If expressed as percentage (for example 90%) it will be computed over layer height.",
    )
    support_material_interface_contact_loops: bool = Field(
        default=False,
        description="Cover the top contact layer of the supports with loops. Disabled by default.",
    )
    support_material_interface_extruder: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=1,
        description="The extruder to use when printing support material interface (1+, 0 to use the current extruder to minimize tool changes). This affects raft too.",
    )
    support_material_interface_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=3,
        description="Number of interface layers to insert between the object(s) and support material.",
    )
    support_material_interface_pattern: Literal[
        "auto", "concentric", "rectilinear"
    ] = Field(
        default="rectilinear",
        description="Pattern used to generate support material interface. Default pattern for non-soluble support interface is Rectilinear, while default pattern for soluble support interface is Concentric.",
    )
    support_material_interface_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Spacing between interface lines. Set zero to get a solid interface.",
    )
    support_material_interface_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Speed for printing support material interface layers. If expressed as percentage (for example 50%) it will be calculated over support material speed.",
    )
    support_material_pattern: Literal[
        "honeycomb", "rectilinear", "rectilinear-grid"
    ] = Field(
        default="rectilinear",
        description="Pattern used to generate support material.",
    )
    support_material_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=2.5, description="Spacing between support material lines."
    )
    support_material_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=60.0, description="Speed for printing support material."
    )
    support_material_style: Literal["grid", "organic", "snug", "tree"] = Field(
        default="grid",
        description="Style and shape of the support towers. Projecting the supports into a regular grid will create more stable supports, while snug support towers will save material and reduce object scarring.",
    )
    support_material_synchronize_layers: bool = Field(
        default=False,
        description="Synchronize support layers with the object print layers. This is useful with multi-material printers, where the extruder switch is expensive. This option is only available when top contact Z distance is set to zero.",
    )
    support_material_threshold: Annotated[int, Field(ge=0.0, le=90.0)] = Field(
        default=0,
        description="Support material will not be generated for overhangs whose slope angle (90° = vertical) is above the given threshold. In other words, this value represent the most horizontal slope (measured from the horizontal plane) that you can print without support material. Set to zero for automatic detection (recommended).",
    )
    support_material_with_sheath: bool = Field(
        default=True,
        description="Add a sheath (a single perimeter line) around the base support. This makes the support more reliable, but also more difficult to remove.",
    )
    support_material_xy_spacing: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="XY separation between an object and its support. If expressed as percentage (for example 50%), it will be calculated over external perimeter width.",
    )
    support_max_bridge_length: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0, description="The max length of a bridge"
    )
    support_max_bridges_on_pillar: Annotated[int, Field(ge=0.0, le=50.0)] = (
        Field(
            default=3,
            description="Maximum number of bridges that can be placed on a pillar. Bridges hold support point pinheads and connect to pillars as small branches.",
        )
    )
    support_max_pillar_link_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0,
        description="The max distance of two pillars to get linked with each other. A zero value will prohibit pillar cascading.",
    )
    support_max_weight_on_model: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0,
        description="Maximum weight of sub-trees that terminate on the model instead of the print bed. The weight is the sum of the lenghts of all branches emanating from the endpoint.",
    )
    support_object_elevation: Annotated[float, Field(ge=0.0, le=150.0)] = Field(
        default=5.0,
        description='How much the supports should lift up the supported object. If "Pad around object" is enabled, this value is ignored.',
    )
    support_pillar_connection_mode: Literal["cross", "dynamic", "zigzag"] = (
        Field(
            default="dynamic",
            description="Controls the bridge type between two neighboring pillars. Can be zig-zag, cross (double zig-zag) or dynamic which will automatically switch between the first two depending on the distance of the two pillars.",
        )
    )
    support_pillar_diameter: Annotated[float, Field(ge=0.0, le=15.0)] = Field(
        default=1.0, description="Diameter in mm of the support pillars"
    )
    support_pillar_widening_factor: Annotated[float, Field(ge=0.0, le=1.0)] = (
        Field(
            default=0.5,
            description="Merging bridges or pillars into another pillars can increase the radius. Zero means no increase, one means full increase. The exact amount of increase is unspecified and can change in the future.",
        )
    )
    support_points_density_relative: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=100,
        description="This is a relative measure of support points density.",
    )
    support_small_pillar_diameter_percent: Annotated[
        float, Field(ge=1.0, le=100.0)
    ] = Field(
        default=50.0,
        description="The percentage of smaller pillars compared to the normal pillar diameter which are used in problematic areas where a normal pilla cannot fit.",
    )
    support_tree_angle: Annotated[float, Field(ge=0.0, le=85.0)] = Field(
        default=40.0,
        description="The maximum angle of the branches, when the branches have to avoid the model. Use a lower angle to make them more vertical and more stable. Use a higher angle to be able to have more reach.",
    )
    support_tree_angle_slow: Annotated[float, Field(ge=10.0, le=85.0)] = Field(
        default=25.0,
        description="The preferred angle of the branches, when they do not have to avoid the model. Use a lower angle to make them more vertical and more stable. Use a higher angle for branches to merge faster.",
    )
    support_tree_branch_diameter: Annotated[
        float, Field(ge=0.10000000149011612, le=100.0)
    ] = Field(
        default=2.0,
        description="The diameter of the thinnest branches of organic support. Thicker branches are more sturdy. Branches towards the base will be thicker than this.",
    )
    support_tree_branch_diameter_angle: Annotated[
        float, Field(ge=0.0, le=15.0)
    ] = Field(
        default=5.0,
        description="The angle of the branches' diameter as they gradually become thicker towards the bottom. An angle of 0 will cause the branches to have uniform thickness over their length. A bit of an angle can increase stability of the organic support.",
    )
    support_tree_branch_diameter_double_wall: Annotated[
        float, Field(ge=0.0, le=100.0)
    ] = Field(
        default=3.0,
        description="Branches with area larger than the area of a circle of this diameter will be printed with double walls for stability. Set this value to zero for no double walls.",
    )
    support_tree_branch_distance: float = Field(
        default=1.0,
        description="How far apart the branches need to be when they touch the model. Making this distance small will cause the tree support to touch the model at more points, causing better overhang but making support harder to remove.",
    )
    support_tree_tip_diameter: Annotated[
        float, Field(ge=0.10000000149011612, le=100.0)
    ] = Field(
        default=0.8, description="Branch tip diameter for organic supports."
    )
    support_tree_top_rate: Annotated[float, Field(ge=5.0)] = Field(
        default=15.0,
        description="Adjusts the density of the support structure used to generate the tips of the branches. A higher value results in better overhangs but the supports are harder to remove, thus it is recommended to enable top support interfaces instead of a high branch density value if dense interfaces are needed.",
    )
    support_tree_type: Literal["branching", "default"] = Field(
        default="default", description="Support tree building strategy"
    )
    supports_enable: bool = Field(
        default=True, description="Generate supports for the models"
    )
    temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[200],
        description="Nozzle temperature for layers after the first one. Set this to zero to disable temperature control commands in the output G-code.",
    )
    template_custom_gcode: str = Field(
        default="", description="This G-code will be used as a custom code"
    )
    thick_bridges: bool = Field(
        default=True,
        description="If enabled, bridges are more reliable, can bridge longer distances, but may look worse. If disabled, bridges look better but are reliable just for shorter bridged distances.",
    )
    thin_walls: bool = Field(
        default=True,
        description="Detect single-width walls (parts where two extrusions don't fit and we need to collapse them into a single trace).",
    )
    thumbnails: str = Field(
        default="",
        description='Picture sizes to be stored into a .gcode / .bgcode and .sl1 / .sl1s / .slx files, in the following format: "XxY/EXT, XxY/EXT, ..."\nCurrently supported extensions are PNG, QOI and JPG.',
    )
    thumbnails_format: Literal["JPG", "PNG", "QOI"] = Field(
        default="PNG",
        description="Format of G-code thumbnails: PNG for best quality, JPG for smallest size, QOI for low memory firmware",
    )
    tilt_down_cycles: list[Annotated[int, Field(ge=0.0, le=10.0)]] = Field(
        default=[1, 1],
        description="Number of cycles to split the rest of the tilt down move.",
    )
    tilt_down_delay: list[Annotated[float, Field(ge=0.0, le=20.0)]] = Field(
        default=[0.0, 0.0], description="The delay between tilt-down cycles."
    )
    tilt_down_finish_speed: list[
        Literal[
            "layer1000",
            "layer1250",
            "layer1500",
            "layer1750",
            "layer200",
            "layer2000",
            "layer2250",
            "layer400",
            "layer600",
            "layer800",
            "move120",
            "move300",
            "move5120",
            "move8000",
        ]
    ] = Field(
        default=["layer1750", "layer1750"],
        description="Sets the final speed for the tilt-down separation move. Too high a speed, especially with less viscous resins, can cause resin to splash out of the tank.",
    )
    tilt_down_finish_speed_slx: list[
        Literal[
            "layer10240",
            "layer11680",
            "layer13120",
            "layer160",
            "layer1600",
            "layer3040",
            "layer4480",
            "layer5920",
            "layer7360",
            "layer8800",
        ]
    ] = Field(
        default=["layer160", "layer160"],
        description="Tilt speed used for the rest of the tilt down move.",
    )
    tilt_down_initial_speed: list[
        Literal[
            "layer1000",
            "layer1250",
            "layer1500",
            "layer1750",
            "layer200",
            "layer2000",
            "layer2250",
            "layer400",
            "layer600",
            "layer800",
            "move120",
            "move300",
            "move5120",
            "move8000",
        ]
    ] = Field(
        default=["layer1750", "layer1750"],
        description="Sets the initial speed for the tilt-down separation move. A high speed may negatively affect print quality or success, especially with certain resins or delicate geometries, but it speeds up the overall print time.",
    )
    tilt_down_initial_speed_slx: list[
        Literal[
            "layer10240",
            "layer11680",
            "layer13120",
            "layer160",
            "layer1600",
            "layer3040",
            "layer4480",
            "layer5920",
            "layer7360",
            "layer8800",
        ]
    ] = Field(
        default=["layer160", "layer160"],
        description="Tilt speed used for an initial portion of tilt down move.",
    )
    tilt_down_offset_delay: list[Annotated[float, Field(ge=0.0, le=20.0)]] = (
        Field(
            default=[0.0, 0.0],
            description="Delay after the tilt reaches 'tilt_down_offset_steps' position.",
        )
    )
    tilt_down_offset_steps: list[Annotated[int, Field(ge=0.0, le=10000.0)]] = (
        Field(
            default=[0, 0],
            description="Defines the distance (steps) over which the 'Tilt down initial speed' is applied. Once this distance is covered, the tilt moves at the 'Tilt down finish speed'. Setting to 0 immediately applies the finish speed. Maximum distance varies by printer, typically around 12,000 steps.",
        )
    )
    tilt_up_cycles: list[Annotated[int, Field(ge=0.0, le=10.0)]] = Field(
        default=[1, 1],
        description="Number of cycles to split the rest of the tilt-up.",
    )
    tilt_up_delay: list[Annotated[float, Field(ge=0.0, le=20.0)]] = Field(
        default=[0.0, 0.0], description="The delay between tilt-up cycles."
    )
    tilt_up_finish_speed: list[
        Literal[
            "layer1000",
            "layer1250",
            "layer1500",
            "layer1750",
            "layer200",
            "layer2000",
            "layer2250",
            "layer400",
            "layer600",
            "layer800",
            "move120",
            "move300",
            "move5120",
            "move8000",
        ]
    ] = Field(
        default=["layer1750", "layer1750"],
        description="Sets the final speed for the tilt-up return movement. Excessive speed, especially with highly viscous resins, can lead to a loss of print quality, or in extreme cases, tilt motor skipping or damage to the print display.",
    )
    tilt_up_finish_speed_slx: list[
        Literal[
            "layer10240",
            "layer11680",
            "layer13120",
            "layer160",
            "layer1600",
            "layer3040",
            "layer4480",
            "layer5920",
            "layer7360",
            "layer8800",
        ]
    ] = Field(
        default=["layer160", "layer160"],
        description="Tilt speed used for the rest of the tilt-up.",
    )
    tilt_up_initial_speed: list[
        Literal[
            "layer1000",
            "layer1250",
            "layer1500",
            "layer1750",
            "layer200",
            "layer2000",
            "layer2250",
            "layer400",
            "layer600",
            "layer800",
            "move120",
            "move300",
            "move5120",
            "move8000",
        ]
    ] = Field(
        default=["move8000", "move8000"],
        description="Sets the initial speed for the tilt-up return movement.",
    )
    tilt_up_initial_speed_slx: list[
        Literal[
            "layer10240",
            "layer11680",
            "layer13120",
            "layer160",
            "layer1600",
            "layer3040",
            "layer4480",
            "layer5920",
            "layer7360",
            "layer8800",
        ]
    ] = Field(
        default=["layer160", "layer160"],
        description="Tilt speed used for an initial portion of tilt up move.",
    )
    tilt_up_offset_delay: list[Annotated[float, Field(ge=0.0, le=20.0)]] = (
        Field(
            default=[0.0, 0.0],
            description="Delay after the tilt reaches 'tilt_up_offset_steps' position.",
        )
    )
    tilt_up_offset_steps: list[Annotated[int, Field(ge=0.0, le=10000.0)]] = (
        Field(
            default=[1200, 1200],
            description="Defines the distance over which the 'Tilt up initial speed' is applied. After this distance, the tilt moves at the 'Tilt up finish speed'. Setting to 0 immediately applies the finish speed.",
        )
    )
    toolchange_gcode: str = Field(
        default="",
        description="This custom code is inserted before every toolchange. Placeholder variables for all PrusaSlicer settings as well as {toolchange_z}, {previous_extruder} and {next_extruder} can be used. When a tool-changing command which changes to the correct extruder is included (such as T{next_extruder}), PrusaSlicer will emit no other such command. It is therefore possible to script custom behaviour both before and after the toolchange.",
    )
    toolchange_ordering: Literal["cyclic", "optimized"] = Field(
        default="optimized",
        description="Determines the order of tool changes on each layer.\nOptimized - Starts with the last used extruder to minimize tool changes.\nCyclic - Uses extruders in a fixed sequential order (1, 2, 3, ...) on every layer.",
    )
    top_fill_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lightning",
        "line",
        "monotonic",
        "monotoniclines",
        "octagramspiral",
        "rectilinear",
        "stars",
        "supportcubic",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonic",
        description="Fill pattern for top infill. This only affects the top visible layer, and not its adjacent solid shells.",
    )
    top_infill_extrusion_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Set this to a non-zero value to set a manual extrusion width for infill for top surfaces. You may want to use thinner extrudates to fill all narrow regions and get a smoother finish. If left zero, default extrusion width will be used if set, otherwise nozzle diameter will be used. If expressed as percentage (for example 90%) it will be computed over layer height.",
    )
    top_one_perimeter_type: Literal["none", "top", "topmost"] = Field(
        default="none",
        description="Use only one perimeter on flat top surface, to give more space to the top infill pattern. Could be applied on topmost surface or all top surfaces.",
    )
    top_solid_infill_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for top solid infill. Set zero to use the value for solid infill.",
    )
    top_solid_infill_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=15.0,
        description="Speed for printing top solid layers (it only applies to the uppermost external layers and not to their internal solid layers). You may want to slow down this to get a nicer surface finish. This can be expressed as a percentage (for example: 80%) over the solid infill speed above. Set to zero for auto.",
    )
    top_solid_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=3,
        description="Number of solid layers to generate on top surfaces.",
    )
    top_solid_min_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="The number of top solid layers is increased above top_solid_layers if necessary to satisfy minimum thickness of top shell. This is useful to prevent pillowing effect when printing with variable layer height.",
    )
    tower_hop_height: list[Annotated[float, Field(ge=0.0, le=100.0)]] = Field(
        default=[0.0, 0.0],
        description="An alternative separation move to tilting. After layer exposure, the platform lifts by this distance. A minimum of 5mm is recommended if tilting is disabled. If you use tilting, we suggest 0mm, although a combination of both is possible.",
    )
    tower_speed: list[
        Literal[
            "layer1",
            "layer11",
            "layer14",
            "layer18",
            "layer2",
            "layer22",
            "layer24",
            "layer3",
            "layer4",
            "layer5",
            "layer8",
        ]
    ] = Field(
        default=["layer22", "layer22"],
        description="Tower speed used for tower raise.",
    )
    travel_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for travel moves. Set zero to disable acceleration control for travel.",
    )
    travel_lift_before_obstacle: list[bool] = Field(
        default=[False],
        description="If enabled, PrusaSlicer detects obstacles along the travel path and makes the slope steeper in case an obstacle might be hit during the initial phase of the travel.",
    )
    travel_max_lift: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Maximum lift height of the ramping lift. It may not be reached if the next position is close to the old one.",
    )
    travel_ramping_lift: list[bool] = Field(
        default=[False],
        description="Generates a ramping lift instead of lifting the extruder directly upwards. The travel is split into two phases: the ramp and the standard horizontal travel. This option helps reduce stringing.",
    )
    travel_short_distance_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Acceleration used for short travel moves. Short travel distance is determined by the retract_before_travel setting.",
    )
    travel_slope: list[Annotated[float, Field(ge=0.0, le=90.0)]] = Field(
        default=[0.0],
        description="Slope of the ramp in the initial phase of the travel.",
    )
    travel_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=130.0,
        description="Speed for travel moves (jumps between distant extrusion points).",
    )
    travel_speed_z: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Speed for movements along the Z axis.\nWhen set to zero, the value is ignored and regular travel speed is used instead.",
    )
    use_firmware_retraction: bool = Field(
        default=False,
        description="This setting uses G10 and G11 commands to have the firmware handle the retraction. Note that this has to be supported by firmware.",
    )
    use_relative_e_distances: bool = Field(
        default=False,
        description="If your firmware requires relative E values, check this, otherwise leave it unchecked. Most firmwares use absolute values.",
    )
    use_tilt: list[bool] = Field(
        default=[True, True],
        description="Enables or disables the tilting function. If disabled, the layer separation is performed using the 'Tower hop height' parameter.",
    )
    use_volumetric_e: bool = Field(
        default=False,
        description="This experimental setting uses outputs the E values in cubic millimeters instead of linear millimeters. If your firmware doesn't already know filament diameter(s), you can put commands like 'M200 D[filament_diameter_0] T0' in your start G-code in order to turn volumetric mode on and use the filament diameter associated to the filament selected in Slic3r. This is only supported in recent Marlin.",
    )
    used_filament_compensation: Annotated[float, Field(ge=0.5, le=2.0)] = Field(
        default=1.0,
        description="Multiplier applied to the filament consumption statistics (length, volume, weight and cost) written into the G-code and shown in the UI. It compensates for printers that extrude slightly more or less than commanded. The extrusion moves themselves are not affected.",
    )
    variable_layer_height: bool = Field(
        default=True,
        description="Some printers or printer setups may have difficulties printing with a variable layer height. Enabled by default.",
    )
    wall_distribution_count: Annotated[int, Field(ge=1.0, le=2147483647.0)] = (
        Field(
            default=1,
            description="The number of perimeters, counted from the center, over which the variation needs to be spread. Lower values mean that the outer perimeters don't change in width.",
        )
    )
    wall_transition_angle: Annotated[float, Field(ge=1.0, le=59.0)] = Field(
        default=10.0,
        description="When to create transitions between even and odd numbers of perimeters. A wedge shape with an angle greater than this setting will not have transitions and no perimeters will be printed in the center to fill the remaining space. Reducing this setting reduces the number and length of these center perimeters, but may leave gaps or overextrude.",
    )
    wall_transition_filter_deviation: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="25%",
        description="Prevent transitioning back and forth between one extra perimeter and one less. This margin extends the range of extrusion widths which follow to [Minimum perimeter width - margin, 2 * Minimum perimeter width + margin]. Increasing this margin reduces the number of transitions, which reduces the number of extrusion starts/stops and travel time. However, large extrusion width variation can lead to under- or overextrusion problems. If expressed as a percentage (for example 25%), it will be computed based on the nozzle diameter.",
    )
    wall_transition_length: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="When transitioning between different numbers of perimeters as the part becomes thinner, a certain amount of space is allotted to split or join the perimeter segments. If expressed as a percentage (for example 100%), it will be computed based on the nozzle diameter.",
    )
    wipe: list[bool] = Field(
        default=[False],
        description="This flag will move the nozzle while retracting to minimize the possible blob on leaky extruders.",
    )
    wipe_into_infill: bool = Field(
        default=False,
        description="Purging after toolchange will be done inside this object's infills. This lowers the amount of waste but may result in longer print time  due to additional travel moves.",
    )
    wipe_into_objects: bool = Field(
        default=False,
        description="Object will be used to purge the nozzle after a toolchange to save material that would otherwise end up in the wipe tower and decrease print time. Colours of the objects will be mixed as a result.",
    )
    wipe_tower: bool = Field(
        default=False,
        description="Multi material printers may need to prime or purge extruders on tool changes. Extrude the excess material into the wipe tower.",
    )
    wipe_tower_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This is the acceleration your printer will use for wipe tower. Set zero to disable acceleration control for the wipe tower.",
    )
    wipe_tower_bridging: float = Field(
        default=10.0,
        description="Maximal distance between supports on sparse infill sections.",
    )
    wipe_tower_brim_width: Annotated[float, Field(ge=0.0)] = Field(
        default=2.0, description="Wipe tower brim width"
    )
    wipe_tower_cone_angle: Annotated[float, Field(ge=0.0, le=90.0)] = Field(
        default=0.0,
        description="Angle at the apex of the cone that is used to stabilize the wipe tower. Larger angle means wider base.",
    )
    wipe_tower_extra_flow: Annotated[float, Field(ge=100.0, le=300.0)] = Field(
        default=100.0,
        description="Extra flow used for the purging lines on the wipe tower. This makes the purging lines thicker or narrower than they normally would be. The spacing is adjusted automatically.",
    )
    wipe_tower_extra_spacing: Annotated[float, Field(ge=100.0, le=300.0)] = (
        Field(
            default=100.0,
            description="Spacing of purge lines on the wipe tower.",
        )
    )
    wipe_tower_extruder: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description="The extruder to use when printing perimeter of the wipe tower. Set to 0 to use the one that is available (non-soluble would be preferred).",
    )
    wipe_tower_no_sparse_layers: bool = Field(
        default=False,
        description="If enabled, the wipe tower will not be printed on layers with no toolchanges. On layers with a toolchange, extruder will travel downward to print the wipe tower. User is responsible for ensuring there is no collision with the print.",
    )
    wipe_tower_width: float = Field(
        default=60.0, description="Width of a wipe tower"
    )
    wiping_volumes_matrix: list[float] = Field(
        default=[
            0.0,
            140.0,
            140.0,
            140.0,
            140.0,
            140.0,
            0.0,
            140.0,
            140.0,
            140.0,
            140.0,
            140.0,
            0.0,
            140.0,
            140.0,
            140.0,
            140.0,
            140.0,
            0.0,
            140.0,
            140.0,
            140.0,
            140.0,
            140.0,
            0.0,
        ],
        description="This matrix describes volumes (in cubic milimetres) required to purge the new filament on the wipe tower for any given pair of tools.",
    )
    wiping_volumes_use_custom_matrix: bool = False
    xy_size_compensation: float = Field(
        default=0.0,
        description="The object will be grown/shrunk in the XY plane by the configured value (negative = inwards, positive = outwards). This might be useful for fine-tuning hole sizes.",
    )
    z_offset: float = Field(
        default=0.0,
        description="This value will be added (or subtracted) from all the Z coordinates in the output G-code. It is used to compensate for bad Z endstop position: for example, if your endstop zero actually leaves the nozzle 0.3mm far from the print bed, set this to -0.3 (or fix your endstop).",
    )
    zcorrection_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description="Number of layers to Z correct to avoid cross layer bleed",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


__all__ = ["PrintOptions"]

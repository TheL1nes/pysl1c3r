# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, model_validator

from slicer_engine.core import BaseOrcaSlicerOptions


class PrintOptions(BaseOrcaSlicerOptions):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
    )
    absolute_correction: float = 0.0
    accel_to_decel_enable: bool = Field(
        default=True,
        description="Klipper's max_accel_to_decel will be adjusted automatically.",
    )
    accel_to_decel_factor: Annotated[float, Field(ge=1.0, le=100.0)] = Field(
        default=50.0,
        description="Klipper's max_accel_to_decel will be adjusted to this %% of acceleration.",
    )
    activate_air_filtration: list[bool] = Field(
        default=[False],
        description="Activate for better air filtration. G-code command: M106 P3 S(0-255)",
    )
    activate_air_filtration_during_print: list[bool] = Field(
        default=[True],
        description="Enable this to override the fan speed set in custom G-code during print.",
    )
    activate_air_filtration_on_completion: list[bool] = Field(
        default=[True],
        description="Enable this to override the fan speed set in custom G-code after print completion.",
    )
    activate_chamber_temp_control: list[bool] = Field(
        default=[False],
        description='Enable this option for automated chamber temperature control. This option activates the emitting of an M191 command before the "machine_start_gcode"\n which sets the chamber temperature and waits until it is reached. In addition, it emits an M141 command at the end of the print to turn off the chamber heater, if present.\n\nThis option relies on the firmware supporting the M191 and M141 commands either via macros or natively and is usually used when an active chamber heater is installed.',
    )
    adaptive_bed_mesh_margin: float = Field(
        default=0.0,
        description="This option determines the additional distance by which the adaptive bed mesh area should be expanded in the XY directions.",
    )
    adaptive_pressure_advance: list[bool] = Field(
        default=[False],
        description="With increasing print speeds (and hence increasing volumetric flow through the nozzle) and increasing accelerations, it has been observed that the effective PA value typically decreases. This means that a single PA value is not always 100% optimal for all features and a compromise value is usually used that does not cause too much bulging on features with lower flow speed and accelerations while also not causing gaps on faster features.\n\nThis feature aims to address this limitation by modeling the response of your printer's extrusion system depending on the volumetric flow speed and acceleration it is printing at. Internally, it generates a fitted model that can extrapolate the needed pressure advance for any given volumetric flow speed and acceleration, which is then emitted to the printer depending on the current print conditions.\n\nWhen enabled, the pressure advance value above is overridden. However, a reasonable default value above is strongly recommended to act as a fallback and for when tool changing.\n\n",
    )
    adaptive_pressure_advance_bridges: list[Annotated[float, Field(le=2.0)]] = (
        Field(
            default=[0.0],
            description="Pressure advance value for bridges. Set to 0 to disable.\n\nA lower PA value when printing bridges helps reduce the appearance of slight under extrusion immediately after bridges. This is caused by the pressure drop in the nozzle when printing in the air and a lower PA helps counteract this.",
        )
    )
    adaptive_pressure_advance_model: list[str] = Field(
        default=["0,0,0\n0,0,0"],
        description="Add sets of pressure advance (PA) values, the volumetric flow speeds and accelerations they were measured at, separated by a comma. One set of values per line. For example\n0.04,3.96,3000\n0.033,3.96,10000\n0.029,7.91,3000\n0.026,7.91,10000\n\nHow to calibrate:\n1. Run the pressure advance test for at least 3 speeds per acceleration value. It is recommended that the test is run for at least the speed of the external perimeters, the speed of the internal perimeters and the fastest feature print speed in your profile (usually its the sparse or solid infill). Then run them for the same speeds for the slowest and fastest print accelerations, and no faster than the recommended maximum acceleration as given by the Klipper input shaper\n2. Take note of the optimal PA value for each volumetric flow speed and acceleration. You can find the flow number by selecting flow from the color scheme drop down and move the horizontal slider over the PA pattern lines. The number should be visible at the bottom of the page. The ideal PA value should be decreasing the higher the volumetric flow is. If it is not, confirm that your extruder is functioning correctly. The slower and with less acceleration you print, the larger the range of acceptable PA values. If no difference is visible, use the PA value from the faster test\n3. Enter the triplets of PA values, Flow and Accelerations in the text box here and save your filament profile.",
    )
    adaptive_pressure_advance_overhangs: list[bool] = Field(
        default=[False],
        description="Enable adaptive PA for overhangs as well as when flow changes within the same feature. This is an experimental option, as if the PA profile is not set accurately, it will cause uniformity issues on the external surfaces before and after overhangs.\n",
    )
    additional_cooling_fan_speed: list[
        Annotated[int, Field(ge=0.0, le=100.0)]
    ] = Field(
        default=[0],
        description="Speed of auxiliary part cooling fan. Auxiliary fan will run at this speed during printing except the first several layers which is defined by no cooling layers.\nPlease enable auxiliary_fan in printer settings to use this feature. G-code command: M106 P2 S(0-255)",
    )
    additional_fan_full_speed_layer: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[0],
        description='Auxiliary fan speed will be ramped up linearly from layer "For the first" to maximum at layer "Full fan speed at layer".\n"Full fan speed at layer" will be ignored if lower than "For the first", in which case the fan will run at maximum allowed speed at layer "For the first" + 1.',
    )
    align_infill_direction_to_model: bool = Field(
        default=False,
        description="Aligns infill, bridge, ironing and surface fill directions to follow the model's orientation on the build plate.\nWhen enabled, directions rotate with the model to maintain optimal strength characteristics.",
    )
    alternate_extra_wall: bool = Field(
        default=False,
        description="This setting adds an extra wall to every other layer. This way the infill gets wedged vertically between the walls, resulting in stronger prints.\n\nWhen this option is enabled, the ensure vertical shell thickness option needs to be disabled.\n\nUsing lightning infill together with this option is not recommended as there is limited infill to anchor the extra perimeters to.",
    )
    area_fill: Annotated[float, Field(ge=0.0)] = 50.0
    auxiliary_fan: bool = Field(
        default=False,
        description="Enable this option if machine has auxiliary part cooling fan. G-code command: M106 P2 S(0-255).",
    )
    bbl_calib_mark_logo: bool = True
    bbl_use_printhost: bool = Field(
        default=False,
        description="Allow controlling BambuLab's printer through 3rd party print hosts.",
    )
    bed_custom_model: str = ""
    bed_custom_texture: str = ""
    bed_exclude_area: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(
        default=[(0.0, 0.0)],
        description='Unprintable area in XY plane. For example, X1 Series printers use the front left corner to cut filament during filament change. The area is expressed as polygon by points in following format: "XxY, XxY, ..."',
    )
    bed_mesh_max: Annotated[tuple[float, float], Field(strict=False)] = Field(
        default=(99999.0, 99999.0),
        description="This option sets the max point for the allowed bed mesh area. Due to the probe's XY offset, most printers are unable to probe the entire bed. To ensure the probe point does not go outside the bed area, the minimum and maximum points of the bed mesh should be set appropriately. OrcaSlicer ensures that adaptive_bed_mesh_min/adaptive_bed_mesh_max values do not exceed these min/max points. This information can usually be obtained from your printer manufacturer. The default setting is (99999, 99999), which means there are no limits, thus allowing probing across the entire bed.",
    )
    bed_mesh_min: Annotated[tuple[float, float], Field(strict=False)] = Field(
        default=(-99999.0, -99999.0),
        description="This option sets the min point for the allowed bed mesh area. Due to the probe's XY offset, most printers are unable to probe the entire bed. To ensure the probe point does not go outside the bed area, the minimum and maximum points of the bed mesh should be set appropriately. OrcaSlicer ensures that adaptive_bed_mesh_min/adaptive_bed_mesh_max values do not exceed these min/max points. This information can usually be obtained from your printer manufacturer. The default setting is (-99999, -99999), which means there are no limits, thus allowing probing across the entire bed.",
    )
    bed_mesh_probe_distance: Annotated[
        tuple[float, float], Field(strict=False)
    ] = Field(
        default=(50.0, 50.0),
        description="This option sets the preferred distance between probe points (grid size) for the X and Y directions, with the default being 50mm for both X and Y.",
    )
    bed_temperature_formula: Literal["by_first_filament", "by_highest_temp"] = (
        Field(
            default="by_highest_temp",
            description="This option determines how the bed temperature is set during slicing: based on the temperature of the first filament or the highest temperature of the printed filaments.",
        )
    )
    before_layer_change_gcode: str = Field(
        default="",
        description="This G-code is inserted at every layer change before the Z lift.",
    )
    best_object_pos: Annotated[tuple[float, float], Field(strict=False)] = (
        Field(
            default=(0.5, 0.5),
            description="Best auto arranging position in range [0,1] w.r.t. bed shape.",
        )
    )
    bottle_cost: Annotated[float, Field(ge=0.0)] = 0.0
    bottle_volume: Annotated[float, Field(ge=50.0)] = 1000.0
    bottle_weight: Annotated[float, Field(ge=0.0)] = 1.0
    bottom_shell_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=3,
        description="This is the number of solid layers of bottom shell, including the bottom surface layer. When the thickness calculated by this value is thinner than bottom shell thickness, the bottom shell layers will be increased.",
    )
    bottom_shell_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="The number of bottom solid layers is increased when slicing if the thickness calculated by bottom shell layers is thinner than this value. This can avoid having too thin shell when layer height is small. 0 means that this setting is disabled and thickness of bottom shell is absolutely determined by bottom shell layers.",
    )
    bottom_solid_infill_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = (
        Field(
            default=1.0,
            description="This factor affects the amount of material for bottom solid infill.\n\nThe actual bottom solid infill flow used is calculated by multiplying this value with the filament flow ratio, and if set, the object's flow ratio.",
        )
    )
    bottom_surface_density: Annotated[float, Field(ge=10.0, le=100.0)] = Field(
        default=100.0,
        description="Density of the bottom surface layer. Intended for aesthetic or functional purposes, not to fix issues such as over-extrusion.\nWARNING: Lowering this value may negatively affect bed adhesion.",
    )
    bottom_surface_filament_id: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description='Filament to print bottom surface.\n"Default" uses the active object/part filament.',
    )
    bottom_surface_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonic",
        description="Line pattern of bottom surface infill, not bridge infill.",
    )
    bridge_acceleration: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="Acceleration of bridges. If the value is expressed as a percentage (e.g. 50%), it will be calculated based on the outer wall acceleration.",
    )
    bridge_angle: Annotated[float, Field(ge=0.0, le=180.0)] = Field(
        default=0.0,
        description="External Bridging angle override.\nIf left to zero, the bridging angle will be calculated automatically for each specific bridge.\nOtherwise the provided angle will be used according to:\n - The absolute coordinates\n - The absolute coordinates + Model rotation: If Align infill direction to model is enabled\n - The optimal automatic angle + this value: If 'Relative Bridge Angle' is enabled\n\nUse 180° for zero absolute angle.",
    )
    bridge_density: Annotated[float, Field(ge=10.0, le=125.0)] = Field(
        default=100.0,
        description="Controls the density (spacing) of external bridge lines.\nTheoretically, 100% means a solid bridge, but due to the tendency of bridge extrusions to sag, 100% may not be sufficient.\n\n- Higher than 100% density (Recommended Max 125%):\n  - Pros: Produces smoother bridge surfaces, as overlapping lines provide additional support during printing.\n  - Cons: Can cause overextrusion, which may reduce lower and upper surface quality and increase the risk of warping.\n\n- Lower than 100% density (Min 10%):\n  - Pros: Can create a string-like first layer. Faster and with better cooling because there is more space for air to circulate around the extruded bridge.\n  - Cons: May lead to sagging and poorer surface finish.",
    )
    bridge_flow: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This value governs the thickness of the external (visible) bridge layer.\nValues above 1.0: Increase the amount of material while maintaining line spacing. This can improve line contact and strength.\nValues below 1.0: Reduce the amount of material while adjusting line spacing to maintain contact. This can improve sagging.\n\nThe actual bridge flow used is calculated by multiplying this value with the filament flow ratio, and if set, the object's flow ratio.",
    )
    bridge_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Line width of the Bridge. If expressed as a %, it will be computed over the nozzle diameter.\nRecommended to use with a higher Bridge density or Bridge flow ratio.\n\nThe maximum value is 100% or the nozzle diameter.\nIf set to 0, the line width will match the Internal solid infill width.",
    )
    bridge_no_support: bool = Field(
        default=False,
        description="Don't support the whole bridge area which make support very large. Bridges can usually be printed directly without support if not very long.",
    )
    bridge_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=25.0,
        description="Speed of the externally visible bridge extrusions.\n\nIn addition, if Slow down for curled perimeters is disabled or Classic overhang mode is enabled, it will be the print speed of overhang walls that are supported by less than 13%, whether they are part of a bridge or an overhang.",
    )
    brim_ears: bool = Field(
        default=False,
        description="Only draw brim over the sharp edges of the model.",
    )
    brim_ears_detection_length: Annotated[float, Field(ge=0.0)] = Field(
        default=1.0,
        description="The geometry will be decimated before detecting sharp angles. This parameter indicates the minimum length of the deviation for the decimation.\n0 to deactivate.",
    )
    brim_ears_max_angle: Annotated[float, Field(ge=0.0, le=180.0)] = Field(
        default=125.0,
        description="Maximum angle to let a brim ear appear.\nIf set to 0, no brim will be created.\nIf set to ~180, brim will be created on everything but straight sections.",
    )
    brim_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for brims.\n\nThe actual brim flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.\n\nNote: The resulting value will not be affected by the first-layer flow ratio.",
    )
    brim_object_gap: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=0.0,
        description="A gap between innermost brim line and object can make brim be removed more easily.",
    )
    brim_type: Literal[
        "auto_brim",
        "brim_ears",
        "inner_only",
        "no_brim",
        "outer_and_inner",
        "outer_only",
        "painted",
    ] = Field(
        default="auto_brim",
        description="This controls the generation of the brim at outer and/or inner side of models. Auto means the brim width is analyzed and calculated automatically.",
    )
    brim_use_efc_outline: bool = Field(
        default=False,
        description="When enabled, the brim is aligned with the first-layer perimeter geometry after Elephant Foot Compensation is applied.\nThis option is intended for cases where Elephant Foot Compensation significantly alters the first-layer footprint.\n\nIf your current setup already works well, enabling it may be unnecessary and can cause the brim to fuse with upper layers.",
    )
    brim_width: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.0,
        description="Distance from model to the outermost brim line.",
    )
    calib_flowrate_topinfill_special_order: bool = False
    chamber_minimal_temperature: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(
        default=[0],
        description='This is the chamber temperature at which printing should start, while the chamber continues heating toward the "Target" chamber temperature. For example, set the Target to 60 and the Minimal to 50 to begin printing once the chamber reaches 50°C, without waiting for the full 60°C.\n\nIt sets a G-code variable named chamber_minimal_temperature, which can be passed to your print start macro or a heat soak macro, like this: PRINT_START (other variables) CHAMBER_MIN_TEMP=[chamber_minimal_temperature].\n\nUnlike the "Target" chamber temperature, this option does not emit any M141/M191 commands; it only exposes the value to your custom G-code. It should not exceed the "Target" chamber temperature.',
    )
    chamber_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[0],
        description="For high-temperature materials like ABS, ASA, PC, and PA, a higher chamber temperature can help suppress or reduce warping and potentially lead to higher interlayer bonding strength. However, at the same time, a higher chamber temperature will reduce the efficiency of air filtration for ABS and ASA.\n\nFor PLA, PETG, TPU, PVA, and other low-temperature materials, this option should be disabled (set to 0) as the chamber temperature should be low to avoid extruder clogging caused by material softening at the heat break.\n\nIf enabled, this parameter also sets a G-code variable named chamber_temperature, which can be used to pass the desired chamber temperature to your print start macro, or a heat soak macro like this: PRINT_START (other variables) CHAMBER_TEMP=[chamber_temperature]. This may be useful if your printer does not support M141/M191 commands, or if you desire to handle heat soaking in the print start macro if no active chamber heater is installed.",
    )
    change_extrusion_role_gcode: str = Field(
        default="",
        description="This G-code is inserted when the extrusion role is changed.",
    )
    change_filament_gcode: str = Field(
        default="",
        description="This G-code is inserted when filament is changed, including T commands to trigger tool change.",
    )
    close_additional_fan_first_x_layers: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[1],
        description="Set special auxiliary cooling fan for the first certain layers.",
    )
    close_fan_the_first_x_layers: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[1],
        description="Turn off all cooling fans for the first few layers. This can be used to improve build plate adhesion.",
    )
    combine_brims: bool = Field(
        default=False,
        description="Combine multiple brims into one when they are close to each other. This can improve brim adhesion.",
    )
    compatible_machine_expression_group: list[str] = Field(default=[])
    compatible_printers: list[str] = Field(default=[])
    compatible_printers_condition: str = Field(
        default="",
        description="A boolean expression using the configuration values of an active printer profile. If this expression evaluates to true, this profile is considered compatible with the active printer profile.",
    )
    compatible_prints: list[str] = Field(default=[])
    compatible_prints_condition: str = Field(
        default="",
        description="A boolean expression using the configuration values of an active print profile. If this expression evaluates to true, this profile is considered compatible with the active print profile.",
    )
    compatible_process_expression_group: list[str] = Field(default=[])
    complete_print_exhaust_fan_speed: list[
        Annotated[int, Field(ge=0.0, le=100.0)]
    ] = Field(
        default=[80],
        description="Speed of exhaust fan after printing completes.",
    )
    cool_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[35],
        description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the Cool Plate.",
    )
    cool_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[35],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the Cool Plate.",
    )
    cooling_tube_length: Annotated[float, Field(ge=0.0)] = Field(
        default=5.0,
        description="Length of the cooling tube to limit space for cooling moves inside it.",
    )
    cooling_tube_retraction: Annotated[float, Field(ge=0.0)] = Field(
        default=91.5,
        description="Distance of the center-point of the cooling tube from the extruder tip.",
    )
    counterbore_hole_bridging: Literal[
        "none", "partiallybridge", "sacrificiallayer"
    ] = Field(
        default="none",
        description="This option creates bridges for counterbore holes, allowing them to be printed without support. Available modes include:\n1. None: No bridge is created\n2. Partially Bridged: Only a part of the unsupported area will be bridged\n3. Sacrificial Layer: A full sacrificial bridge layer is created",
    )
    curr_bed_type: Literal[
        "Cool Plate",
        "Default Plate",
        "Engineering Plate",
        "High Temp Plate",
        "Supertack Plate",
        "Textured Cool Plate",
        "Textured PEI Plate",
    ] = Field(
        default="Cool Plate", description="Bed types supported by the printer."
    )
    default_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=500.0,
        description="The default acceleration of both normal printing and travel except initial layer.",
    )
    default_bed_type: str = Field(
        default="",
        description="Default bed type for the printer (supports both numeric and string format).",
    )
    default_filament_colour: list[str] = Field(
        default=[""],
        description="Default filament color.\nRight click to reset value to system default.",
    )
    default_filament_profile: list[str] = Field(
        default=[],
        description="Default filament profile when switching to this machine profile.",
    )
    default_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="Default jerk."
    )
    default_junction_deviation: Annotated[
        float, Field(ge=0.0, le=0.30000001192092896)
    ] = Field(
        default=0.0,
        description="Marlin Firmware Junction Deviation (replaces the traditional XY Jerk setting).",
    )
    default_nozzle_volume_type: list[Literal["High Flow", "Standard"]] = Field(
        default=["Standard"],
        description="Default Nozzle volume type for extruders in this printer.",
    )
    default_print_profile: str = Field(
        default="",
        description="Default process profile when switching to this machine profile.",
    )
    default_sla_material_profile: str = ""
    default_sla_print_profile: str = ""
    deretraction_speed: list[float] = Field(
        default=[0.0],
        description="Speed for reloading filament into the nozzle. Zero means same speed of retraction.",
    )
    detect_narrow_internal_solid_infill: bool = Field(
        default=True,
        description="This option will auto-detect narrow internal solid infill areas. If enabled, the concentric pattern will be used for the area to speed up printing. Otherwise, the rectilinear pattern will be used by default.",
    )
    detect_overhang_wall: bool = Field(
        default=True,
        description="Detect the overhang percentage relative to line width and use different speed to print. For 100%% overhang, bridge speed is used.",
    )
    detect_thin_wall: bool = Field(
        default=False,
        description="Detect thin walls which can't contain two line widths, and use single line to print. Maybe not printed very well, because it's not a closed loop.",
    )
    different_settings_to_system: list[str] = Field(default=[])
    disable_m73: bool = Field(
        default=False,
        description="Disable generating of the M73: Set remaining print time in the final G-code.",
    )
    display_height: Annotated[float, Field(ge=1.0)] = 68.0
    display_mirror_x: bool = True
    display_mirror_y: bool = False
    display_orientation: Literal["landscape", "portrait"] = "portrait"
    display_pixels_x: Annotated[int, Field(ge=100.0, le=2147483647.0)] = 2560
    display_pixels_y: Annotated[int, Field(ge=100.0, le=2147483647.0)] = 1440
    display_width: Annotated[float, Field(ge=1.0)] = 120.0
    dont_filter_internal_bridges: Literal["disabled", "limited", "nofilter"] = (
        Field(
            default="disabled",
            description="This option can help reduce pillowing on top surfaces in heavily slanted or curved models.\nBy default, small internal bridges are filtered out and the internal solid infill is printed directly over the sparse infill. This works well in most cases, speeding up printing without too much compromise on top surface quality.\nHowever, in heavily slanted or curved models, especially where too low a sparse infill density is used, this may result in curling of the unsupported solid infill, causing pillowing.\nEnabling limited filtering or no filtering will print internal bridge layer over slightly unsupported internal solid infill. The options below control the sensitivity of the filtering, i.e. they control where internal bridges are created:\n1. Filter - enables this option. This is the default behavior and works well in most cases\n2. Limited filtering - creates internal bridges on heavily slanted surfaces while avoiding unnecessary bridges. This works well for most difficult models\n3. No filtering - creates internal bridges on every potential internal overhang. This option is useful for heavily slanted top surface models; however, in most cases, it creates too many unnecessary bridges.",
        )
    )
    dont_slow_down_outer_wall: list[bool] = Field(
        default=[False],
        description="If enabled, this setting will ensure external perimeters are not slowed down to meet the minimum layer time. This is particularly helpful in the below scenarios:\n1. To avoid changes in shine when printing glossy filaments\n2. To avoid changes in external wall speed which may create slight wall artifacts that appear like Z banding\n3. To avoid printing at speeds which cause VFAs (fine artifacts) on the external walls",
    )
    draft_shield: Literal["disabled", "enabled"] = Field(
        default="disabled",
        description="A draft shield is useful to protect an ABS or ASA print from warping and detaching from print bed due to wind draft. It is usually needed only with open frame printers, i.e. without an enclosure.\n\nEnabled = skirt is as tall as the highest printed object. Otherwise 'Skirt height' is used.\nNote: With the draft shield active, the skirt will be printed at skirt distance from the object. Therefore, if brims are active it may intersect with them. To avoid this, increase the skirt distance value.\n",
    )
    during_print_exhaust_fan_speed: list[
        Annotated[int, Field(ge=0.0, le=100.0)]
    ] = Field(
        default=[60],
        description="Speed of exhaust fan during printing. This speed will override the speed in filament custom G-code.",
    )
    elefant_foot_compensation: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Shrinks the first layer on build plate to compensate for elephant foot effect.",
    )
    elefant_foot_compensation_layers: Annotated[
        int, Field(ge=1.0, le=2147483647.0)
    ] = Field(
        default=1,
        description="The number of layers on which the elephant foot compensation will be active. The first layer will be shrunk by the elephant foot compensation value, then the next layers will be linearly shrunk less, up to the layer indicated by this value.",
    )
    elefant_foot_layers_density: Annotated[float, Field(ge=50.0, le=100.0)] = (
        Field(
            default=100.0,
            description="Density of internal solid infill for Elephant foot layers compensation.\nThe initial value for the second layer is set.\nSubsequent layers become linearly denser by the height specified in elefant_foot_compensation_layers.",
        )
    )
    elefant_foot_min_width: Annotated[float, Field(ge=0.0)] = 0.2
    emit_machine_limits_to_gcode: bool = Field(
        default=True,
        description="If enabled, the machine limits will be emitted to G-code file.\nThis option will be ignored if the G-code flavor is set to Klipper.",
    )
    enable_arc_fitting: bool = Field(
        default=False,
        description="Enable this to get a G-code file which has G2 and G3 moves. The fitting tolerance is same as the resolution.\n\nNote: For Klipper machines, this option is recommended to be disabled. Klipper does not benefit from arc commands as these are split again into line segments by the firmware. This results in a reduction in surface quality as line segments are converted to arcs by the slicer and then back to line segments by the firmware.",
    )
    enable_extra_bridge_layer: Literal[
        "apply_to_all",
        "disabled",
        "external_bridge_only",
        "internal_bridge_only",
    ] = Field(
        default="disabled",
        description="This option enables the generation of an extra bridge layer over internal and/or external bridges.\n\nExtra bridge layers help improve bridge appearance and reliability, as the solid infill is better supported. This is especially useful in fast printers, where the bridge and solid infill speeds vary greatly. The extra bridge layer results in reduced pillowing on top surfaces, as well as reduced separation of the external bridge layer from its surrounding perimeters.\n\nIt is generally recommended to set this to at least 'External bridge only', unless specific issues with the sliced model are found.\n\nOptions:\n1. Disabled - does not generate second bridge layers. This is the default and is set for compatibility purposes\n2. External bridge only - generates second bridge layers for external-facing bridges only. Please note that small bridges that are shorter or narrower than the set number of perimeters will be skipped as they would not benefit from a second bridge layer. If generated, the second bridge layer will be extruded parallel to the first bridge layer to reinforce the bridge strength\n3. Internal bridge only - generates second bridge layers for internal bridges over sparse infill only. Please note that the internal bridges count towards the top shell layer count of your model. The second internal bridge layer will be extruded as close to perpendicular to the first as possible. If multiple regions in the same island, with varying bridge angles are present, the last region of that island will be selected as the angle reference\n4. Apply to all - generates second bridge layers for both internal and external-facing bridges\n",
    )
    enable_filament_dynamic_map: bool = Field(
        default=False,
        description="Enable dynamic filament mapping during print.",
    )
    enable_filament_ramming: bool = Field(
        default=True, description="Enable filament ramming"
    )
    enable_long_retraction_when_cut: Annotated[
        int, Field(ge=-2147483648.0, le=2147483647.0)
    ] = 0
    enable_overhang_bridge_fan: list[bool] = Field(
        default=[True],
        description="Enable this option to allow adjustment of the part cooling fan speed for specifically for overhangs, internal and external bridges. Setting the fan speed specifically for these features can improve overall print quality and reduce warping.",
    )
    enable_overhang_speed: bool = Field(
        default=True,
        description="Enable this option to slow printing down for different overhang degree.",
    )
    enable_power_loss_recovery: Literal[
        "disable", "enable", "printer_configuration"
    ] = Field(
        default="printer_configuration",
        description="Choose how to control power loss recovery. When set to Printer configuration, the slicer will not emit power loss recovery G-code and will leave the printer's configuration unchanged. Applicable to Bambu Lab or Marlin 2 firmware based printers.",
    )
    enable_pressure_advance: list[bool] = Field(
        default=[False],
        description="Enable pressure advance, auto calibration result will be overwritten once enabled.",
    )
    enable_prime_tower: bool = Field(
        default=False,
        description="The wiping tower can be used to clean up the residue on the nozzle and stabilize the chamber pressure inside the nozzle, in order to avoid appearance defects when printing objects.",
    )
    enable_support: bool = Field(
        default=False, description="Enable support generation."
    )
    enable_tower_interface_cooldown_during_tower: bool = Field(
        default=False,
        description="When interface-layer temperature boost is active, set the nozzle back to print temperature at the start of the prime tower so it cools down during the tower.",
    )
    enable_tower_interface_features: bool = Field(
        default=False,
        description="Enable optimized prime tower interface behavior when different materials meet.",
    )
    enable_wrapping_detection: bool = Field(
        default=False, description="Enable clumping detection"
    )
    enforce_support_layers: Annotated[int, Field(ge=0.0, le=5000.0)] = 0
    eng_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[45],
        description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the Engineering Plate.",
    )
    eng_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=300.0)]
    ] = Field(
        default=[45],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the Engineering Plate.",
    )
    ensure_vertical_shell_thickness: Literal[
        "ensure_all", "ensure_critical_only", "ensure_moderate", "none"
    ] = Field(
        default="ensure_all",
        description="Add solid infill near sloping surfaces to guarantee the vertical shell thickness (top+bottom solid layers)\nNone: No solid infill will be added anywhere. Caution: Use this option carefully if your model has sloped surfaces\nCritical Only: Avoid adding solid infill for walls\nModerate: Add solid infill for heavily sloping surfaces only\nAll: Add solid infill for all suitable sloping surfaces\nDefault value is All.",
    )
    exclude_object: bool = Field(
        default=False,
        description="Enable this option to add EXCLUDE OBJECT command in G-code.",
    )
    exposure_time: Annotated[float, Field(ge=0.0)] = 10.0
    extra_loading_move: float = Field(
        default=-2.0,
        description="When set to zero, the distance the filament is moved from parking position during load is exactly the same as it was moved back during unload. When positive, it is loaded further, if negative, the loading move is shorter than unloading.",
    )
    extra_perimeters_on_overhangs: bool = Field(
        default=False,
        description="Create additional perimeter paths over steep overhangs and areas where bridges cannot be anchored.",
    )
    extra_solid_infills: str = Field(
        default="",
        description="Insert solid infill at specific layers. Use N to insert every Nth layer, N#K to insert K consecutive solid layers every N layers (K is optional, e.g. '5#' equals '5#1'), or a comma-separated list (e.g. 1,7,9) to insert at explicit layers. Layers are 1-based.",
    )
    extruder: (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None = None
    extruder_ams_count: list[str] = Field(
        default=[], description="AMS counts per extruder."
    )
    extruder_clearance_height_to_lid: Annotated[float, Field(ge=0.0)] = Field(
        default=120.0,
        description="Distance of the nozzle tip to the lid. Used for collision avoidance in by-object printing.",
    )
    extruder_clearance_height_to_rod: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="Distance of the nozzle tip to the lower rod. Used for collision avoidance in by-object printing.",
    )
    extruder_clearance_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="Clearance radius around extruder. Used for collision avoidance in by-object printing.",
    )
    extruder_colour: list[str] = Field(
        default=[""], description="Only used as a visual help on UI."
    )
    extruder_offset: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(default=[(0.0, 0.0)])
    extruder_printable_area: list[
        list[Annotated[tuple[float, float], Field(strict=False)]]
    ] = Field(default=[])
    extruder_printable_height: list[
        (Annotated[float, Field(ge=0.0, le=1000.0)]) | None
    ] = Field(
        default=[0.0],
        description="Maximum printable height of this extruder which is limited by mechanism of printer.",
    )
    extruder_type: list[Literal["Bowden", "Direct Drive"]] = Field(
        default=["Direct Drive"],
        description="This setting is only used for initial value of manual calibration of pressure advance. Bowden extruder usually has larger PA value. This setting doesn't influence normal slicing.",
    )
    extruder_variant_list: list[str] = Field(
        default=["Direct Drive Standard"], description="Extruder variant list."
    )
    extrusion_rate_smoothing_external_perimeter_only: bool = Field(
        default=False,
        description="Applies extrusion rate smoothing only on external perimeters and overhangs. This can help reduce artefacts due to sharp speed transitions on externally visible overhangs without impacting the print speed of features that will not be visible to the user.",
    )
    faded_layers: Annotated[int, Field(ge=3.0, le=20.0)] = 10
    fan_cooling_layer_time: list[Annotated[float, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[60.0],
            description="Part cooling fan will be enabled for layers of which estimated time is shorter than this value. Fan speed is interpolated between the minimum and maximum fan speeds according to layer printing time.",
        )
    )
    fan_kickstart: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Emit a max fan speed command for this amount of seconds before reducing to target speed to kick-start the cooling fan.\nThis is useful for fans where a low PWM/power may be insufficient to get the fan started spinning from a stop, or to get the fan up to speed faster.\nSet to 0 to deactivate.",
    )
    fan_max_speed: list[Annotated[float, Field(ge=0.0, le=100.0)]] = Field(
        default=[100.0],
        description="Part cooling fan speed may be increased when auto cooling is enabled. This is the maximum speed for the part cooling fan.",
    )
    fan_min_speed: list[Annotated[float, Field(ge=0.0, le=100.0)]] = Field(
        default=[20.0], description="Minimum speed for part cooling fan."
    )
    fan_speedup_overhangs: bool = Field(
        default=True,
        description="Will only take into account the delay for the cooling of overhangs.",
    )
    fan_speedup_time: float = Field(
        default=0.0,
        description="Start the fan this number of seconds earlier than its target start time (you can use fractional seconds). It assumes infinite acceleration for this time estimation, and will only take into account G1 and G0 moves (arc fitting is unsupported).\nIt won't move fan commands from custom G-code (they act as a sort of 'barrier').\nIt won't move fan commands into the start G-code if the 'only custom start G-code' is activated.\nUse 0 to deactivate.",
    )
    fast_tilt_time: Annotated[float, Field(ge=0.0)] = 5.0
    filament_adaptive_volumetric_speed: list[(bool) | None] = Field(
        default=[False],
        description="When enabled, the extrusion flow is limited by the smaller of the fitted value (calculated from line width and layer height) and the user-defined maximum flow. When disabled, only the user-defined maximum flow is applied.\n\nNote: Experimental and incomplete feature imported from BBS. Functional for some profiles that already have the variable saved.",
    )
    filament_adhesiveness_category: list[
        Annotated[int, Field(ge=0.0, le=2147483647.0)]
    ] = Field(default=[0], description="Filament category.")
    filament_change_extrusion_role_gcode: list[str] = Field(
        default=[""],
        description="This G-code is inserted when the extrusion role is changed for the active filament.",
    )
    filament_change_length: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0],
        description="When changing the extruder, it is recommended to extrude a certain length of filament from the original extruder. This helps minimize nozzle oozing.",
    )
    filament_colour: list[str] = Field(
        default=["#F2754E"], description="Only used as a visual help on UI."
    )
    filament_colour_type: list[str] = Field(default=["1"])
    filament_cooling_before_tower: list[(float) | None] = Field(
        default=[10.0],
        description="Temperature drop before entering filament tower",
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
    filament_cooling_moves: list[Annotated[int, Field(ge=0.0, le=20.0)]] = (
        Field(
            default=[4],
            description="Filament is cooled by being moved back and forth in the cooling tubes. Specify desired number of these moves.",
        )
    )
    filament_cost: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0], description="Filament price. For statistics only."
    )
    filament_density: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0], description="Filament density. For statistics only."
    )
    filament_deretraction_speed: list[(float) | None] = Field(
        default=[0.0],
        description="Speed for reloading filament into the nozzle. Zero means same speed of retraction.",
    )
    filament_diameter: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.75],
        description="Filament diameter is used to calculate extrusion in G-code, so it is important and should be accurate.",
    )
    filament_end_gcode: list[str] = Field(
        default=[" "],
        description="End G-code when finishing the printing of this filament.",
    )
    filament_extruder_variant: list[str] = Field(
        default=["Direct Drive Standard"],
        description="Filament's extruder variant.",
    )
    filament_flow_ratio: list[
        (Annotated[float, Field(ge=0.0, le=2.0)]) | None
    ] = Field(
        default=[1.0],
        description="The material may have volumetric change after switching between molten and crystalline states. This setting changes all extrusion flow of this filament in G-code proportionally. The recommended value range is between 0.95 and 1.05. You may be able to tune this value to get a nice flat surface if there is slight overflow or underflow.",
    )
    filament_flush_temp: list[
        (Annotated[int, Field(ge=0.0, le=1500.0)]) | None
    ] = Field(
        default=[0],
        description="Temperature when flushing filament. 0 indicates the upper bound of the recommended nozzle temperature range.",
    )
    filament_flush_volumetric_speed: list[
        (Annotated[float, Field(ge=0.0, le=200.0)]) | None
    ] = Field(
        default=[0.0],
        description="Volumetric speed when flushing filament. 0 indicates the max volumetric speed.",
    )
    filament_ids: list[str] = Field(default=[])
    filament_ironing_flow: list[
        (Annotated[float, Field(ge=0.0, le=100.0)]) | None
    ] = Field(
        default=[None],
        description="Filament-specific override for ironing flow. This allows you to customize the ironing flow for each filament type. Too high value results in overextrusion on the surface.",
    )
    filament_ironing_inset: list[
        (Annotated[float, Field(ge=0.0, le=100.0)]) | None
    ] = Field(
        default=[None],
        description="Filament-specific override for ironing inset. This allows you to customize the distance to keep from the edges when ironing for each filament type.",
    )
    filament_ironing_spacing: list[
        (Annotated[float, Field(ge=0.0, le=1.0)]) | None
    ] = Field(
        default=[None],
        description="Filament-specific override for ironing line spacing. This allows you to customize the spacing between ironing lines for each filament type.",
    )
    filament_ironing_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = (
        Field(
            default=[None],
            description="Filament-specific override for ironing speed. This allows you to customize the print speed of ironing lines for each filament type.",
        )
    )
    filament_is_support: list[bool] = Field(
        default=[False],
        description="Support material is commonly used to print supports and support interfaces.",
    )
    filament_loading_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[28.0],
        description="Speed used for loading the filament on the wipe tower.",
    )
    filament_loading_speed_start: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[3.0],
        description="Speed used at the very beginning of loading phase.",
    )
    filament_long_retractions_when_cut: list[(bool) | None] = Field(
        default=[False],
        description="Experimental feature: Retracting and cutting off the filament at a longer distance during changes to minimize purge. While this reduces flush significantly, it may also raise the risk of nozzle clogs or other printing problems.",
    )
    filament_map: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1], description="Filament map to extruder.")
    filament_map_mode: Literal["Auto For Flush", "Auto For Match", "Manual"] = (
        Field(
            default="Auto For Flush",
            description="Filament mapping mode used as plate param.",
        )
    )
    filament_max_volumetric_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[2.0],
            description="This setting stands for how much volume of filament can be melted and extruded per second. Printing speed is limited by max volumetric speed, in case of too high and unreasonable speed setting. Can't be zero.",
        )
    )
    filament_minimal_purge_on_wipe_tower: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[15.0],
        description="After a tool change, the exact position of the newly loaded filament inside the nozzle may not be known, and the filament pressure is likely not yet stable. Before purging the print head into an infill or a sacrificial object, Orca Slicer will always prime this amount of material into the wipe tower to produce successive infill or sacrificial object extrusions reliably.",
    )
    filament_multi_colour: list[str] = Field(default=[""])
    filament_multitool_ramming: list[bool] = Field(
        default=[False],
        description="Perform ramming when using multi-tool printer (i.e. when the 'Single Extruder Multimaterial' in Printer Settings is unchecked). When checked, a small amount of filament is rapidly extruded on the wipe tower just before the tool change. This option is only used when the wipe tower is enabled.",
    )
    filament_multitool_ramming_flow: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[10.0],
            description="Flow used for ramming the filament before the tool change.",
        )
    )
    filament_multitool_ramming_volume: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[10.0],
            description="The volume to be rammed before the tool change.",
        )
    )
    filament_notes: list[str] = Field(
        default=[""],
        description="You can put your notes regarding the filament here.",
    )
    filament_printable: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[3], description="The filament is printable in extruder.")
    filament_ramming_parameters: list[str] = Field(
        default=[
            "120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6"
        ],
        description="This string is edited by RammingDialog and contains ramming specific parameters.",
    )
    filament_retract_before_wipe: list[(float) | None] = Field(
        default=[100.0],
        description="The length of fast retraction before wipe, relative to retraction length.",
    )
    filament_retract_lift_above: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place above the specified absolute Z.",
    )
    filament_retract_lift_below: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place below the specified absolute Z.",
    )
    filament_retract_lift_enforce: list[
        (Literal["All Surfaces", "Bottom Only", "Top Only", "Top and Bottom"])
        | None
    ] = Field(
        default=["All Surfaces"],
        description="Enforce Z-Hop behavior. This setting is impacted by the above settings (Only lift Z above/below).",
    )
    filament_retract_restart_extra: list[(float) | None] = Field(
        default=[0.0],
        description="When the retraction is compensated after the travel move, the extruder will push this additional amount of filament. This setting is rarely needed.",
    )
    filament_retract_when_changing_layer: list[(bool) | None] = Field(
        default=[False], description="Force a retraction when changes layer."
    )
    filament_retraction_distances_when_cut: list[
        (Annotated[float, Field(ge=10.0, le=18.0)]) | None
    ] = Field(
        default=[18.0],
        description="Experimental feature: Retraction length before cutting off during filament change.",
    )
    filament_retraction_length: list[(float) | None] = Field(
        default=[0.8],
        description="Some amount of material in extruder is pulled back to avoid ooze during long travel. Set zero to disable retraction.",
    )
    filament_retraction_minimum_travel: list[(float) | None] = Field(
        default=[2.0],
        description="Only trigger retraction when the travel distance is longer than this threshold.",
    )
    filament_retraction_speed: list[(float) | None] = Field(
        default=[30.0],
        description="Speed for retracting filament from the nozzle.",
    )
    filament_self_index: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1], description="Filament self index.")
    filament_settings_id: list[str] = Field(default=[""])
    filament_shrink: list[Annotated[float, Field(ge=50.0, le=150.0)]] = Field(
        default=[100.0],
        description="Enter the shrinkage percentage that the filament will get after cooling (94% if you measure 94mm instead of 100mm). The part will be scaled in XY to compensate. For multi-material prints, ensure filament shrinkage matches across all used filaments\nBe sure to allow enough space between objects, as this compensation is done after the checks.",
    )
    filament_shrinkage_compensation_z: list[
        Annotated[float, Field(ge=50.0, le=150.0)]
    ] = Field(
        default=[100.0],
        description="Enter the shrinkage percentage that the filament will get after cooling (94% if you measure 94mm instead of 100mm). The part will be scaled in Z to compensate.",
    )
    filament_soluble: list[bool] = Field(
        default=[False],
        description="Soluble material is commonly used to print supports and support interfaces.",
    )
    filament_stamping_distance: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description='If set to non-zero value, filament is moved toward the nozzle between the individual cooling moves ("stamping"). This option configures how long this movement should be before the filament is retracted again.',
    )
    filament_stamping_loading_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(default=[0.0], description="Speed used for stamping.")
    )
    filament_start_gcode: list[str] = Field(
        default=[" "],
        description="Start G-code when starting the printing of this filament.",
    )
    filament_toolchange_delay: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Time to wait after the filament is unloaded. May help to get reliable tool changes with flexible materials that may need more time to shrink to original dimensions.",
    )
    filament_tower_interface_pre_extrusion_dist: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[10.0],
        description="Pre-extrusion distance for prime tower interface layer (where different materials meet).",
    )
    filament_tower_interface_pre_extrusion_length: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[0.0],
        description="Pre-extrusion length for prime tower interface layer (where different materials meet).",
    )
    filament_tower_interface_print_temp: list[
        Annotated[int, Field(ge=-1.0, le=2147483647.0)]
    ] = Field(
        default=[-1],
        description="Print temperature for prime tower interface layer (where different materials meet). If set to -1, use max recommended nozzle temperature.",
    )
    filament_tower_interface_purge_volume: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[20.0],
        description="Purge length for prime tower interface layer (where different materials meet).",
    )
    filament_tower_ironing_area: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[4.0],
        description="Ironing area for prime tower interface layer (where different materials meet).",
    )
    filament_type: list[str] = Field(
        default=["PLA"], description="The material type of filament."
    )
    filament_unloading_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[90.0],
        description="Speed used for unloading the filament on the wipe tower (does not affect initial part of unloading just after ramming).",
    )
    filament_unloading_speed_start: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[100.0],
            description="Speed used for unloading the tip of the filament immediately after ramming.",
        )
    )
    filament_vendor: list[str] = Field(
        default=["(Undefined)"],
        description="Vendor of filament. For show only.",
    )
    filament_wipe: list[(bool) | None] = Field(
        default=[False],
        description="Move nozzle along the last extrusion path when retracting to clean any leaked material on the nozzle. This can minimize blobs when printing a new part after traveling.",
    )
    filament_wipe_distance: list[(Annotated[float, Field(ge=0.0)]) | None] = (
        Field(
            default=[1.0],
            description="Describe how long the nozzle will move along the last path when retracting.\n\nDepending on how long the wipe operation lasts, how fast and long the extruder/filament retraction settings are, a retraction move may be needed to retract the remaining filament.\n\nSetting a value in the retract amount before wipe setting below will perform any excess retraction before the wipe, else it will be performed after.",
        )
    )
    filament_z_hop: list[(Annotated[float, Field(ge=0.0, le=5.0)]) | None] = (
        Field(
            default=[0.4],
            description="Whenever the retraction is done, the nozzle is lifted a little to create clearance between nozzle and the print. It prevents nozzle from hitting the print when travel move. Using spiral lines to lift Z can prevent stringing.",
        )
    )
    filament_z_hop_types: list[
        (Literal["Auto Lift", "Normal Lift", "Slope Lift", "Spiral Lift"])
        | None
    ] = Field(default=["Slope Lift"], description="Type of Z-hop.")
    file_start_gcode: str = Field(
        default="",
        description="G-code written at the very top of the output file, before any other content. Useful for adding metadata that printer firmware reads from the first lines of the file (e.g. estimated print time, filament usage). Supports placeholders like {print_time_sec} and {used_filament_length}.",
    )
    filename_format: str = Field(
        default="{input_filename_base}_{filament_type[initial_tool]}_{print_time}.gcode",
        description="Users can define the project file name when exporting.",
    )
    fill_multiline: Annotated[int, Field(ge=1.0, le=10.0)] = Field(
        default=1,
        description="Using multiple lines for the infill pattern, if supported by infill pattern.",
    )
    filter_out_gap_fill: float = Field(
        default=0.0,
        description="Don't print gap fill with a length is smaller than the threshold specified (in mm). This setting applies to top, bottom and solid infill and, if using the classic perimeter generator, to wall gap fill.",
    )
    first_layer_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material on the first layer for the extrusion path roles listed in this section.\n\nFor the first layer, the actual flow ratio for each path role (does not affect brims and skirts) will be multiplied by this value.",
    )
    first_layer_print_sequence: list[Annotated[int, Field(ge=0.0, le=16.0)]] = (
        Field(default=[0])
    )
    first_layer_sequence_choice: Literal["Auto", "Customize"] = "Auto"
    first_x_layer_fan_speed: list[Annotated[float, Field(ge=0.0, le=100.0)]] = (
        Field(
            default=[0.0],
            description="Special auxiliary cooling fan speed, effective only for the first x layers.",
        )
    )
    flashforge_serial_number: str = Field(
        default="",
        description="Flashforge local API requires the printer serial number.",
    )
    flush_into_infill: bool = Field(
        default=False,
        description="Purging after filament change will be done inside objects' infills. This may lower the amount of waste and decrease the print time. If the walls are printed with transparent filament, the mixed color infill will be seen outside. It will not take effect, unless the prime tower is enabled.",
    )
    flush_into_objects: bool = Field(
        default=False,
        description="This object will be used to purge the nozzle after a filament change to save filament and decrease the print time. Colors of the objects will be mixed as a result. It will not take effect unless the prime tower is enabled.",
    )
    flush_into_support: bool = Field(
        default=True,
        description="Purging after filament change will be done inside objects' support. This may lower the amount of waste and decrease the print time. It will not take effect, unless the prime tower is enabled.",
    )
    flush_multiplier: list[float] = Field(
        default=[0.3],
        description="The actual flushing volumes is equal to the flush multiplier multiplied by the flushing volumes in the table.",
    )
    flush_volumes_matrix: list[float] = Field(
        default=[
            0.0,
            280.0,
            280.0,
            280.0,
            280.0,
            0.0,
            280.0,
            280.0,
            280.0,
            280.0,
            0.0,
            280.0,
            280.0,
            280.0,
            280.0,
            0.0,
        ]
    )
    flush_volumes_vector: list[float] = Field(
        default=[140.0, 140.0, 140.0, 140.0, 140.0, 140.0, 140.0, 140.0]
    )
    full_fan_speed_layer: list[Annotated[int, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[0],
            description='Fan speed will be ramped up linearly from zero at layer "close_fan_the_first_x_layers" to maximum at layer "full_fan_speed_layer". "full_fan_speed_layer" will be ignored if lower than "close_fan_the_first_x_layers", in which case the fan will be running at maximum allowed speed at layer "close_fan_the_first_x_layers" + 1.',
        )
    )
    fuzzy_skin: Literal[
        "all", "allwalls", "disabled_fuzzy", "external", "hole", "none"
    ] = Field(
        default="disabled_fuzzy",
        description="Randomly jitter while printing the wall, so that the surface has a rough look. This setting controls the fuzzy position.",
    )
    fuzzy_skin_first_layer: bool = Field(
        default=False,
        description="Whether to apply fuzzy skin on the first layer.",
    )
    fuzzy_skin_layers_between_ripple_offset: Annotated[
        int, Field(ge=1.0, le=2147483647.0)
    ] = Field(
        default=1,
        description="Specifies how many consecutive layers share the same ripple phase before the offset is applied.\nFor example:\n- 1 = Layer 1 is printed with the base ripple pattern, then layer 2 is shifted by the configured offset, then layer 3 returns to the base pattern, and so on.\n- 3 = Layers 1 to 3 are printed with the base ripple pattern, then layers 4 to 6 are shifted by the configured offset, then layers 7 to 9 return to the base pattern, etc.",
    )
    fuzzy_skin_mode: Literal["combined", "displacement", "extrusion"] = Field(
        default="displacement",
        description="Fuzzy skin generation mode. Works only with Arachne!\nDisplacement: Сlassic mode when the pattern is formed by shifting the nozzle sideways from the original path.\nExtrusion: The mode when the pattern formed by the amount of extruded plastic. This is the fast and straight algorithm without unnecessary nozzle shake that gives a smooth pattern. But it is more useful for forming loose walls in the entire they array.\nCombined: Joint mode [Displacement] + [Extrusion]. The appearance of the walls is similar to [Displacement] Mode, but it leaves no pores between the perimeters.\n\nAttention! The [Extrusion] and [Combined] modes works only the fuzzy_skin_thickness parameter not more than the thickness of printed loop. At the same time, the width of the extrusion for a particular layer should also not be below a certain level. It is usually equal 15-25%% of a layer height. Therefore, the maximum fuzzy skin thickness with a perimeter width of 0.4 mm and a layer height of 0.2 mm will be 0.4-(0.2*0.25)=±0.35mm! If you enter a higher parameter than this, the error Flow::spacing() will displayed, and the model will not be sliced. You can choose this number until this error is repeated.",
    )
    fuzzy_skin_noise_type: Literal[
        "billow", "classic", "perlin", "ridgedmulti", "ripple", "voronoi"
    ] = Field(
        default="classic",
        description="Noise type to use for fuzzy skin generation:\nClassic: Classic uniform random noise.\nPerlin: Perlin noise, which gives a more consistent texture.\nBillow: Similar to perlin noise, but clumpier.\nRidged Multifractal: Ridged noise with sharp, jagged features. Creates marble-like textures.\nVoronoi: Divides the surface into voronoi cells, and displaces each one by a random amount. Creates a patchwork texture.\nRipple: Uniform ripple pattern that ripples left and right of the original path. Repeating pattern, woven appearance.",
    )
    fuzzy_skin_octaves: Annotated[int, Field(ge=1.0, le=10.0)] = Field(
        default=4,
        description="The number of octaves of coherent noise to use. Higher values increase the detail of the noise, but also increase computation time.",
    )
    fuzzy_skin_persistence: Annotated[
        float, Field(ge=0.009999999776482582, le=1.0)
    ] = Field(
        default=0.5,
        description="The decay rate for higher octaves of the coherent noise. Lower values will result in smoother noise.",
    )
    fuzzy_skin_point_distance: Annotated[
        float, Field(ge=0.009999999776482582, le=5.0)
    ] = Field(
        default=0.30000001192092896,
        description="The average distance between the random points introduced on each line segment.",
    )
    fuzzy_skin_ripple_offset: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=50.0,
        description="Shifts the ripple phase forward along the print path by the specified percentage of a wavelength each layer period.\n- 0% keeps every layer identical.\n- 50% shifts the pattern by half a wavelength, effectively inverting the phase.\n- 100% shifts the pattern by a full wavelength, returning to the original phase.\n\nThe shift is applied once every number of layers set by Layers between ripple offset, so layers within the same group are printed identically.",
    )
    fuzzy_skin_ripples_per_layer: Annotated[
        int, Field(ge=1.0, le=2147483647.0)
    ] = Field(
        default=15,
        description="Controls how many full cycles of ripples will be added per layer.",
    )
    fuzzy_skin_scale: Annotated[
        float, Field(ge=0.10000000149011612, le=500.0)
    ] = Field(
        default=1.0,
        description="The base size of the coherent noise features, in mm. Higher values will result in larger features.",
    )
    fuzzy_skin_thickness: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=0.2,
        description="The width within which to jitter. It's advised to be below outer wall line width.",
    )
    gamma_correction: Annotated[float, Field(ge=0.0, le=1.0)] = 1.0
    gap_fill_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for filling the gaps.\n\nThe actual gap filling flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    gap_fill_target: Literal["everywhere", "nowhere", "topbottom"] = Field(
        default="nowhere",
        description="Enables gap fill for the selected solid surfaces. The minimum gap length that will be filled can be controlled from the filter out tiny gaps option below.\n\nOptions:\n1. Everywhere: Applies gap fill to top, bottom and internal solid surfaces for maximum strength\n2. Top and Bottom surfaces: Applies gap fill to top and bottom surfaces only, balancing print speed, reducing potential over extrusion in the solid infill and making sure the top and bottom surfaces have no pinhole gaps\n3. Nowhere: Disables gap fill for all solid infill areas\n\nNote that if using the classic perimeter generator, gap fill may also be generated between perimeters, if a full width line cannot fit between them. That perimeter gap fill is not controlled by this setting.\n\nIf you would like all gap fill, including the classic perimeter generated one, removed, set the filter out tiny gaps value to a large number, like 999999.\n\nHowever this is not advised, as gap fill between perimeters is contributing to the model's strength. For models where excessive gap fill is generated between perimeters, a better option would be to switch to the arachne wall generator and use this option to control whether the cosmetic top and bottom surface gap fill is generated.",
    )
    gap_infill_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=30.0,
        description="Speed of gap infill. Gap usually has irregular line width and should be printed more slowly.",
    )
    gcode_add_line_number: bool = Field(
        default=False,
        description="Enable this to add line number(Nx) at the beginning of each G-code line.",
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
        default="marlin",
        description="What kind of G-code the printer is compatible with.",
    )
    gcode_label_objects: bool = Field(
        default=True,
        description="Enable this to add comments into the G-code labeling print moves with what object they belong to, which is useful for the Octoprint CancelObject plug-in. This setting is NOT compatible with Single Extruder Multi Material setup and Wipe into Object / Wipe into Infill.",
    )
    grab_length: list[Annotated[float, Field(ge=0.0)]] = Field(default=[0.0])
    gyroid_optimized: bool = Field(
        default=False,
        description="Tightens the gyroid wave along the Z (vertical) axis at low infill density to shorten the effective vertical column length and improve Z-axis compression buckling resistance. Filament use is preserved. No effect at ~30% sparse infill density and above. Only applies when Sparse infill pattern is set to Gyroid.",
    )
    has_filament_switcher: bool = Field(
        default=False,
        description="Printer has a filament switcher hardware (e.g., AMS).",
    )
    has_scarf_joint_seam: bool = False
    head_wrap_detect_zone: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(default=[])
    high_current_on_filament_swap: bool = Field(
        default=False,
        description="It may be beneficial to increase the extruder motor current during the filament exchange sequence to allow for rapid ramming feed rates and to overcome resistance when loading a filament with an ugly shaped tip.",
    )
    hole_to_polyhole: bool = Field(
        default=False,
        description="Search for almost-circular holes that span more than one layer and convert the geometry to polyholes. Use the nozzle size and the (biggest) diameter to compute the polyhole.\nSee http://hydraraptor.blogspot.com/2011/02/polyholes.html",
    )
    hole_to_polyhole_threshold: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.01,
        description="Maximum defection of a point to the estimated radius of the circle.\nAs cylinders are often exported as triangles of varying size, points may not be on the circle circumference. This setting allows you some leeway to broaden the detection.\nIn mm or in % of the radius.",
    )
    hole_to_polyhole_twisted: bool = Field(
        default=True, description="Rotate the polyhole every layer."
    )
    hollowing_closing_distance: Annotated[float, Field(ge=0.0, le=10.0)] = 2.0
    hollowing_enable: bool = False
    hollowing_min_thickness: Annotated[float, Field(ge=1.0, le=10.0)] = 3.0
    hollowing_quality: Annotated[float, Field(ge=0.0, le=1.0)] = 0.5
    host_type: Literal[
        "3dprinteros",
        "astrobox",
        "crealityprint",
        "duet",
        "elegoolink",
        "esp3d",
        "flashair",
        "flashforge",
        "mks",
        "moonraker",
        "obico",
        "octoprint",
        "prusaconnect",
        "prusalink",
        "repetier",
        "simplyprint",
    ] = Field(
        default="octoprint",
        description="Orca Slicer can upload G-code files to a printer host. This field must contain the kind of the host.",
    )
    hot_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[45],
        description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the High Temp Plate.",
    )
    hot_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=-2147483648.0, le=300.0)]
    ] = Field(
        default=[45],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the High Temp Plate.",
    )
    idle_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[0],
        description="Nozzle temperature when the tool is currently not used in multi-tool setups. This is only used when 'Ooze prevention' is active in Print Settings. Set to 0 to disable.",
    )
    independent_support_layer_height: bool = Field(
        default=True,
        description="Support layer uses layer height independent with object layer. This is to support customizing Z-gap and save print time. This option will be invalid when the prime tower is enabled.",
    )
    infill_anchor: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="400%",
        description="Connect an infill line to an internal perimeter with a short segment of an additional perimeter. If expressed as percentage (example: 15%) it is calculated over infill extrusion width. Orca Slicer tries to connect two close infill lines to a short perimeter segment. If no such perimeter segment shorter than infill_anchor_max is found, the infill line is connected to a perimeter segment at just one side and the length of the perimeter segment taken is limited to this parameter, but no longer than anchor_length_max.\nSet this parameter to zero to disable anchoring perimeters connected to a single infill line.",
    )
    infill_anchor_max: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=20.0,
        description="Connect an infill line to an internal perimeter with a short segment of an additional perimeter. If expressed as percentage (example: 15%) it is calculated over infill extrusion width. Orca Slicer tries to connect two close infill lines to a short perimeter segment. If no such perimeter segment shorter than this parameter is found, the infill line is connected to a perimeter segment at just one side and the length of the perimeter segment taken is limited to infill_anchor, but no longer than this parameter.\nIf set to 0, the old algorithm for infill connection will be used, it should create the same result as with 1000 & 0.",
    )
    infill_combination: bool = Field(
        default=False,
        description="Automatically Combine sparse infill of several layers to print together to reduce time. Wall is still printed with original layer height.",
    )
    infill_combination_max_layer_height: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Maximum layer height for the combined sparse infill.\n\nSet it to 0 or 100% to use the nozzle diameter (for maximum reduction in print time) or a value of ~80% to maximize sparse infill strength.\n\nThe number of layers over which infill is combined is derived by dividing this value with the layer height and rounded down to the nearest decimal.\n\nUse either absolute mm values (eg. 0.32mm for a 0.4mm nozzle) or % values (eg 80%). This value must not be larger than the nozzle diameter.",
    )
    infill_direction: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=45.0,
        description="Angle for sparse infill pattern, which controls the start or main direction of line.",
    )
    infill_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=9.0, description="Jerk for infill."
    )
    infill_lock_depth: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=1.0,
        description="The parameter sets the overlapping depth between the interior and skin.",
    )
    infill_overhang_angle: Annotated[float, Field(ge=15.0, le=75.0)] = Field(
        default=60.0,
        description="The angle of the infill angled lines. 60° will result in a pure honeycomb.",
    )
    infill_shift_step: Annotated[float, Field(ge=0.0, le=10.0)] = Field(
        default=0.4,
        description="This parameter adds a slight displacement to each layer of infill to create a cross texture.",
    )
    infill_wall_overlap: float = Field(
        default=15.0,
        description="Infill area is enlarged slightly to overlap with wall for better bonding. The percentage value is relative to line width of sparse infill. Set this value to ~10-15% to minimize potential over extrusion and accumulation of material resulting in rough top surfaces.",
    )
    inherits: str = Field(default="", description="Name of parent profile.")
    inherits_group: list[str] = Field(default=[])
    initial_exposure_time: Annotated[float, Field(ge=0.0)] = 15.0
    initial_layer_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=300.0,
        description="Acceleration of the first layer. Using a lower value can improve build plate adhesion.",
    )
    initial_layer_height: Annotated[float, Field(ge=0.0)] = 0.3
    initial_layer_infill_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=60.0,
        description="Speed of solid infill part of the first layer.",
    )
    initial_layer_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=9.0, description="Jerk for the first layer."
    )
    initial_layer_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of the first layer. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    initial_layer_min_bead_width: Annotated[float, Field(ge=0.0)] = Field(
        default=85.0,
        description="The minimum wall width that should be used for the first layer is recommended to be set to the same size as the nozzle. This adjustment is expected to enhance adhesion.",
    )
    initial_layer_print_height: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="Height of the first layer. Making the first layer height thicker can improve build plate adhesion.",
    )
    initial_layer_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=30.0,
        description="Speed of the first layer except the solid infill part.",
    )
    initial_layer_travel_acceleration: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Travel acceleration of first layer.\nThe percentage value is relative to Travel Acceleration.",
    )
    initial_layer_travel_jerk: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Travel jerk of first layer.\nThe percentage value is relative to Travel Jerk.",
    )
    initial_layer_travel_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(default="100%", description="Travel speed of the first layer.")
    inner_wall_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=10000.0, description="Acceleration of inner walls."
    )
    inner_wall_filament_id: Annotated[int, Field(ge=0.0, le=2147483647.0)] = (
        Field(
            default=0,
            description='Filament to print inner walls.\n"Default" uses the active object/part filament.',
        )
    )
    inner_wall_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for inner walls.\n\nThe actual inner wall flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    inner_wall_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=9.0, description="Jerk of inner walls."
    )
    inner_wall_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of inner wall. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    inner_wall_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=60.0, description="Speed of inner wall."
    )
    input_shaping_damp_x: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.1,
        description="Damping ratio for the X axis input shaper.\nZero will use the firmware damping ratio.\nTo disable input shaping, use the Disable type.\nRRF: X and Y values are equal.",
    )
    input_shaping_damp_y: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.1,
        description="Damping ratio for the Y axis input shaper.\nZero will use the firmware damping ratio.\nTo disable input shaping, use the Disable type.",
    )
    input_shaping_emit: bool = Field(
        default=False,
        description="Override firmware input shaping settings.\nIf disabled, firmware settings are used.",
    )
    input_shaping_freq_x: Annotated[float, Field(ge=0.0, le=1000.0)] = Field(
        default=0.0,
        description="Resonant frequency for the X axis input shaper.\nZero will use the firmware frequency.\nTo disable input shaping, use the Disable type.\nRRF: X and Y values are equal.",
    )
    input_shaping_freq_y: Annotated[float, Field(ge=0.0, le=1000.0)] = Field(
        default=0.0,
        description="Resonant frequency for the Y axis input shaper.\nZero will use the firmware frequency.\nTo disable input shaping, use the Disable type.",
    )
    input_shaping_type: Literal[
        "2HUMP_EI",
        "3HUMP_EI",
        "DAA",
        "Default",
        "Disable",
        "EI",
        "EI2",
        "EI3",
        "MZV",
        "ZV",
        "ZVD",
        "ZVDD",
        "ZVDDD",
    ] = Field(
        default="Default",
        description="Choose the input shaper algorithm.\nDefault uses the firmware default settings.\nDisable turns off input shaping in the firmware.",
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
    interlocking_beam_width: Annotated[
        float, Field(ge=0.009999999776482582)
    ] = Field(
        default=0.8,
        description="The width of the interlocking structure beams.",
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
        default=22.5, description="Orientation of interlock beams."
    )
    internal_bridge_angle: Annotated[float, Field(ge=0.0, le=180.0)] = Field(
        default=0.0,
        description="Internal Bridging angle override.\nIf left to zero, the bridging angle will be calculated automatically for each specific bridge.\nOtherwise the provided angle will be used according to:\n - The absolute coordinates\n - The absolute coordinates + Model rotation: If Align infill direction to model is enabled\n - The optimal automatic angle + this value: If 'Relative Bridge Angle' is enabled\n\nUse 180° for zero absolute angle.",
    )
    internal_bridge_density: Annotated[float, Field(ge=10.0, le=125.0)] = Field(
        default=100.0,
        description="Controls the density (spacing) of internal bridge lines.\nInternal bridges act as intermediate support between sparse infill and top solid infill and can strongly affect top surface quality.\n\n- Higher than 100% density (Recommended Max 125%):\n  - Pros: Improves internal bridge strength and support under top layers, reducing sagging and improving top-surface finish.\n  - Cons: Increases material use and print time; excessive density may cause overextrusion and internal stresses.\n\n- Lower than 100% density (Min 10%):\n  - Pros: Can reduce pillowing and improve cooling (more airflow through the bridge), and may speed up printing.\n  - Cons: May reduce internal support, increasing the risk of sagging and top surface defects.\n\nThis option works particularly well when combined with the second internal bridge over infill option to improve bridging further before solid infill is extruded.",
    )
    internal_bridge_fan_speed: list[
        Annotated[int, Field(ge=-1.0, le=100.0)]
    ] = Field(
        default=[-1],
        description="The part cooling fan speed used for all internal bridges. Set to -1 to use the overhang fan speed settings instead.\n\nReducing the internal bridges fan speed, compared to your regular fan speed, can help reduce part warping due to excessive cooling applied over a large surface for a prolonged period of time.",
    )
    internal_bridge_flow: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This value governs the thickness of the internal bridge layer. This is the first layer over sparse infill so increasing it may increase strength and upper layer quality.\nValues above 1.0: Increase the amount of material while maintaining line spacing. This can improve line contact and strength.\nValues below 1.0: Reduce the amount of material while adjusting line spacing to maintain contact. This can improve sagging.\n\nThe actual bridge flow used is calculated by multiplying this value with the filament flow ratio, and if set, the object's flow ratio.",
    )
    internal_bridge_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="150%",
        description="Speed of internal bridges. If the value is expressed as a percentage, it will be calculated based on the bridge_speed. Default value is 150%.",
    )
    internal_solid_filament_id: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description='Filament to print internal solid infill.\n"Default" uses the active object/part filament.',
    )
    internal_solid_infill_acceleration: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Acceleration of internal solid infill. If the value is expressed as a percentage (e.g. 100%), it will be calculated based on the default acceleration.",
    )
    internal_solid_infill_flow_ratio: Annotated[
        float, Field(ge=0.0, le=2.0)
    ] = Field(
        default=1.0,
        description="This factor affects the amount of material for internal solid infill.\n\nThe actual internal solid infill flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    internal_solid_infill_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of internal solid infill. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    internal_solid_infill_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonic",
        description="Line pattern of internal solid infill. if the detect narrow internal solid infill be enabled, the concentric pattern will be used for the small area.",
    )
    internal_solid_infill_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=100.0,
        description="Speed of internal solid infill, not the top and bottom surface.",
    )
    ironing_angle: Annotated[float, Field(ge=0.0, le=359.0)] = Field(
        default=0.0,
        description="The angle of ironing lines offset from the top surface.",
    )
    ironing_angle_fixed: bool = Field(
        default=False, description="Use a fixed absolute angle for ironing."
    )
    ironing_expansion: Annotated[float, Field(ge=-100.0, le=100.0)] = Field(
        default=0.0, description="Expand or contract the ironing area."
    )
    ironing_fan_speed: list[Annotated[int, Field(ge=-1.0, le=100.0)]] = Field(
        default=[-1],
        description="This part cooling fan speed is applied when ironing. Setting this parameter to a lower than regular speed reduces possible nozzle clogging due to the low volumetric flow rate, making the interface smoother.\nSet to -1 to disable it.",
    )
    ironing_flow: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=10.0,
        description="The amount of material to extrude during ironing. Relative to flow of normal layer height. Too high value results in overextrusion on the surface.",
    )
    ironing_inset: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.0,
        description="The distance to keep from the edges. A value of 0 sets this to half of the nozzle diameter.",
    )
    ironing_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="rectilinear",
        description="The pattern that will be used when ironing.",
    )
    ironing_spacing: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.1, description="The distance between the lines of ironing."
    )
    ironing_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=20.0, description="Print speed of ironing lines."
    )
    ironing_type: Literal["no ironing", "solid", "top", "topmost"] = Field(
        default="no ironing",
        description="Ironing is using small flow to print on same height of surface again to make flat surface more smooth. This setting controls which layer being ironed.",
    )
    is_infill_first: bool = Field(
        default=False,
        description="Order of wall/infill. When the tickbox is unchecked the walls are printed first, which works best in most cases.\n\nPrinting infill first may help with extreme overhangs as the walls have the neighbouring infill to adhere to. However, the infill will slightly push out the printed walls where it is attached to them, resulting in a worse external surface finish. It can also cause the infill to shine through the external surfaces of the part.",
    )
    lateral_lattice_angle_1: Annotated[float, Field(ge=-75.0, le=75.0)] = Field(
        default=-45.0,
        description="The angle of the first set of Lateral lattice elements in the Z direction. Zero is vertical.",
    )
    lateral_lattice_angle_2: Annotated[float, Field(ge=-75.0, le=75.0)] = Field(
        default=45.0,
        description="The angle of the second set of Lateral lattice elements in the Z direction. Zero is vertical.",
    )
    layer_change_gcode: str = Field(
        default="",
        description="This G-code is inserted at every layer change after the Z lift.",
    )
    layer_height: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="Slicing height for each layer. Smaller layer height means more accurate and more printing time.",
    )
    lightning_overhang_angle: Annotated[float, Field(ge=5.0, le=85.0)] = Field(
        default=45.0,
        description="Maximum overhang angle for Lightning infill support propagation.",
    )
    lightning_prune_angle: Annotated[float, Field(ge=5.0, le=85.0)] = Field(
        default=45.0,
        description="Controls how aggressively short or unsupported Lightning branches are pruned.\nThis angle is converted internally to a per-layer distance.",
    )
    lightning_straightening_angle: Annotated[float, Field(ge=5.0, le=85.0)] = (
        Field(
            default=45.0,
            description="Maximum straightening angle used to simplify Lightning branches.",
        )
    )
    line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Default line width if other line widths are set to 0. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    long_retractions_when_cut: list[bool] = Field(
        default=[False],
        description="Experimental feature: Retracting and cutting off the filament at a longer distance during changes to minimize purge. While this reduces flush significantly, it may also raise the risk of nozzle clogs or other printing problems.",
    )
    long_retractions_when_ec: list[(bool) | None] = Field(default=[False])
    machine_end_gcode: str = Field(
        default="M104 S0 ; turn off temperature\nG28 X0  ; home X axis\nM84     ; disable motors\n",
        description="End G-code when finishing the entire print.",
    )
    machine_load_filament_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Time to load new filament when switch filament. It's usually applicable for single-extruder multi-material machines. For tool changers or multi-tool machines, it's typically 0. For statistics only.",
    )
    machine_max_acceleration_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[5000.0, 5000.0],
        description="Maximum acceleration of the E axis",
    )
    machine_max_acceleration_extruding: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[1500.0, 1250.0],
        description="Maximum acceleration for extruding (M204 P)",
    )
    machine_max_acceleration_retracting: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[1500.0, 1250.0],
        description="Maximum acceleration for retracting (M204 R)",
    )
    machine_max_acceleration_travel: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[0.0, 0.0],
            description="Maximum acceleration for travel (M204 T), it only applies to Marlin 2.",
        )
    )
    machine_max_acceleration_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1000.0, 1000.0],
        description="Maximum acceleration of the X axis",
    )
    machine_max_acceleration_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1000.0, 1000.0],
        description="Maximum acceleration of the Y axis",
    )
    machine_max_acceleration_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum acceleration of the Z axis"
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
    machine_max_junction_deviation: list[
        Annotated[float, Field(ge=0.0, le=0.30000001192092896)]
    ] = Field(
        default=[0.009999999776482582],
        description="Maximum junction deviation (M205 J, only apply if JD > 0 for Marlin Firmware\nIf your Marlin 2 printer uses Classic Jerk set this value to 0.)",
    )
    machine_max_speed_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[120.0, 120.0], description="Maximum speed of E axis"
    )
    machine_max_speed_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum speed of X axis"
    )
    machine_max_speed_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum speed of Y axis"
    )
    machine_max_speed_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[12.0, 12.0], description="Maximum speed of Z axis"
    )
    machine_min_extruding_rate: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0, 0.0], description="Minimum speed for extruding (M205 S)"
    )
    machine_min_travel_rate: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0, 0.0], description="Minimum travel speed (M205 T)"
    )
    machine_pause_gcode: str = Field(
        default="",
        description="This G-code will be used as a code for the pause print. Users can insert pause G-code in the G-code viewer.",
    )
    machine_start_gcode: str = Field(
        default="G28 ; home all axes\nG1 Z5 F5000 ; lift nozzle\n",
        description="Start G-code when starting the entire print.",
    )
    machine_tool_change_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Time taken to switch tools. It's usually applicable for tool changers or multi-tool machines. For single-extruder multi-material machines, it's typically 0. For statistics only.",
    )
    machine_unload_filament_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Time to unload old filament when switch filament. It's usually applicable for single-extruder multi-material machines. For tool changers or multi-tool machines, it's typically 0. For statistics only.",
    )
    make_overhang_printable: bool = Field(
        default=False,
        description="Modify the geometry to print overhangs without support material.",
    )
    make_overhang_printable_angle: Annotated[float, Field(ge=0.0, le=90.0)] = (
        Field(
            default=55.0,
            description="Maximum angle of overhangs to allow after making more steep overhangs printable.90° will not change the model at all and allow any overhang, while 0 will replace all overhangs with conical material.",
        )
    )
    make_overhang_printable_hole_size: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Maximum area of a hole in the base of the model before it's filled by conical material. A value of 0 will fill all the holes in the model base.",
    )
    manual_filament_change: bool = Field(
        default=False,
        description="Enable this option to omit the custom Change filament G-code only at the beginning of the print. The tool change command (e.g., T0) will be skipped throughout the entire print. This is useful for manual multi-material printing, where we use M600/PAUSE to trigger the manual filament change action.",
    )
    master_extruder_id: Annotated[
        int, Field(ge=-2147483648.0, le=2147483647.0)
    ] = Field(default=1, description="Default extruder id to place filament.")
    material_colour: str = "#29B2B2"
    material_correction: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0, 1.0, 1.0]
    )
    material_correction_x: Annotated[float, Field(ge=0.0)] = 1.0
    material_correction_y: Annotated[float, Field(ge=0.0)] = 1.0
    material_correction_z: Annotated[float, Field(ge=0.0)] = 1.0
    material_density: Annotated[float, Field(ge=0.0)] = 1.0
    material_print_speed: Literal["fast", "slow"] = "fast"
    material_type: str = "Tough"
    material_vendor: str = ""
    max_bridge_length: Annotated[float, Field(ge=0.0)] = Field(
        default=10.0,
        description="Max length of bridges that don't need support. Set it to 0 if you want all bridges to be supported, and set it to a very large value if you don't want any bridges to be supported.",
    )
    max_exposure_time: Annotated[float, Field(ge=0.0)] = 100.0
    max_initial_exposure_time: Annotated[float, Field(ge=0.0)] = 150.0
    max_layer_height: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="The highest printable layer height for the extruder. Used to limit the maximum layer height when enable adaptive layer height.",
    )
    max_resonance_avoidance_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=120.0, description="Maximum speed of resonance avoidance."
    )
    max_travel_detour_distance: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Maximum detour distance for avoiding crossing wall. Don't detour if the detour distance is larger than this value. Detour length could be specified either as an absolute value or as percentage (for example 50%) of a direct travel path. Zero to disable.",
    )
    max_volumetric_extrusion_rate_slope: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=0.0,
            description="This parameter smooths out sudden extrusion rate changes that happen when the printer transitions from printing a high flow (high speed/larger width) extrusion to a lower flow (lower speed/smaller width) extrusion and vice versa.\n\nIt defines the maximum rate by which the extruded volumetric flow in mm³/s can change over time. Higher values mean higher extrusion rate changes are allowed, resulting in faster speed transitions.\n\nA value of 0 disables the feature.\n\nFor a high speed, high flow direct drive printer (like the Bambu lab or Voron) this value is usually not needed. However it can provide some marginal benefit in certain cases where feature speeds vary greatly. For example, when there are aggressive slowdowns due to overhangs. In these cases a high value of around 300-350 mm³/s² is recommended as this allows for just enough smoothing to assist pressure advance achieve a smoother flow transition.\n\nFor slower printers without pressure advance, the value should be set much lower. A value of 10-15 mm³/s² is a good starting point for direct drive extruders and 5-10 mm³/s² for Bowden style.\n\nThis feature is known as Pressure Equalizer in Prusa slicer.\n\nNote: this parameter disables arc fitting.",
        )
    )
    max_volumetric_extrusion_rate_slope_segment_length: Annotated[
        float, Field(ge=0.5, le=5.0)
    ] = Field(
        default=3.0,
        description="A lower value results in smoother extrusion rate transitions. However, this results in a significantly larger G-code file and more instructions for the printer to process.\n\nDefault value of 3 works well for most cases. If your printer is stuttering, increase this value to reduce the number of adjustments made.\n\nAllowed values: 0.5-5",
    )
    min_bead_width: Annotated[float, Field(ge=0.0)] = Field(
        default=85.0,
        description="Width of the wall that will replace thin features (according to the Minimum feature size) of the model. If the Minimum wall width is thinner than the thickness of the feature, the wall will become as thick as the feature itself. It's expressed as a percentage over nozzle diameter.",
    )
    min_exposure_time: Annotated[float, Field(ge=0.0)] = 0.0
    min_feature_size: Annotated[float, Field(ge=0.0)] = Field(
        default=25.0,
        description="Minimum thickness of thin features. Model features that are thinner than this value will not be printed, while features thicker than than this value will be widened to the minimum wall width. It's expressed as a percentage over nozzle diameter.",
    )
    min_initial_exposure_time: Annotated[float, Field(ge=0.0)] = 0.0
    min_layer_height: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.07],
        description="The lowest printable layer height for the extruder. Used to limit the minimum layer height when enable adaptive layer height.",
    )
    min_length_factor: Annotated[float, Field(ge=0.0, le=25.0)] = Field(
        default=0.5,
        description="Adjust this value to prevent short, unclosed walls from being printed, which could increase print time. Higher values remove more and longer walls.\n\nNOTE: Bottom and top surfaces will not be affected by this value to prevent visual gaps on the outside of the model. Adjust 'One wall threshold' in the Advanced settings below to adjust the sensitivity of what is considered a top-surface. 'One wall threshold' is only visible if this setting is set above the default value of 0.5, or if single-wall top surfaces is enabled.",
    )
    min_resonance_avoidance_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=70.0, description="Minimum speed of resonance avoidance."
    )
    min_skirt_length: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Minimum filament extrusion length in mm when printing the skirt. Zero means this feature is disabled.\n\nUsing a non-zero value is useful if the printer is set up to print without a prime line.\nFinal number of loops is not taking into account while arranging or validating objects distance. Increase loop number in such case.",
    )
    min_width_top_surface: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="300%",
        description="If a top surface has to be printed and it's partially covered by another layer, it won't be considered at a top layer where its width is below this value. This can be useful to not let the 'one perimeter on top' trigger on surface that should be covered only by perimeters. This value can be a mm or a % of the perimeter extrusion width.\nWarning: If enabled, artifacts can be created if you have some thin features on the next layer, like letters. Set this setting to 0 to remove these artifacts.",
    )
    minimum_sparse_infill_area: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0,
        description="Sparse infill areas smaller than this threshold value are replaced by internal solid infill.",
    )
    mmu_segmented_region_interlocking_depth: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=0.0,
            description='Interlocking depth of a segmented region. It will be ignored if "mmu_segmented_region_max_width" is zero or if "mmu_segmented_region_interlocking_depth" is bigger than "mmu_segmented_region_max_width". Zero disables this feature.',
        )
    )
    mmu_segmented_region_max_width: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Maximum width of a segmented region. Zero disables this feature.",
    )
    notes: str = Field(
        default="",
        description="You can put here your personal notes. This text will be added to the G-code header comments.",
    )
    nozzle_diameter: list[Annotated[float, Field(le=100.0)]] = Field(
        default=[0.4], description="The diameter of nozzle."
    )
    nozzle_flush_dataset: list[
        (Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]) | None
    ] = Field(default=[0])
    nozzle_height: Annotated[float, Field(ge=0.0)] = Field(
        default=2.5, description="The height of nozzle tip."
    )
    nozzle_hrc: Annotated[int, Field(ge=0.0, le=500.0)] = Field(
        default=0,
        description="The nozzle's hardness. Zero means no checking for nozzle's hardness during slicing.",
    )
    nozzle_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[200],
        description="Nozzle temperature for layers after the initial one.",
    )
    nozzle_temperature_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(
        default=[200],
        description="Nozzle temperature for printing the first layer when using this filament.",
    )
    nozzle_temperature_range_high: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(default=[240])
    nozzle_temperature_range_low: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(default=[190])
    nozzle_type: list[
        (
            Literal[
                "brass",
                "hardened_steel",
                "stainless_steel",
                "tungsten_carbide",
                "undefine",
            ]
        )
        | None
    ] = Field(
        default=["undefine"],
        description="The metallic material of nozzle. This determines the abrasive resistance of nozzle, and what kind of filament can be printed.",
    )
    nozzle_volume: list[(float) | None] = Field(
        default=[0.0],
        description="Volume of nozzle between the cutter and the end of nozzle.",
    )
    nozzle_volume_type: list[Literal["High Flow", "Standard"]] = Field(
        default=["Standard"], description="Nozzle volume type for extruders."
    )
    only_one_wall_first_layer: bool = Field(
        default=False,
        description="Use only one wall on first layer, to give more space to the bottom infill pattern.",
    )
    only_one_wall_top: bool = Field(
        default=False,
        description="Use only one wall on flat top surfaces, to give more space to the top infill pattern.",
    )
    ooze_prevention: bool = Field(
        default=False,
        description="This option will drop the temperature of the inactive extruders to prevent oozing.",
    )
    other_layers_print_sequence: list[
        Annotated[int, Field(ge=0.0, le=16.0)]
    ] = Field(default=[0])
    other_layers_print_sequence_nums: Annotated[
        int, Field(ge=-2147483648.0, le=2147483647.0)
    ] = 0
    other_layers_sequence_choice: Literal["Auto", "Customize"] = "Auto"
    outer_wall_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=500.0,
        description="Acceleration of outer wall. Using a lower value can improve quality.",
    )
    outer_wall_filament_id: Annotated[int, Field(ge=0.0, le=2147483647.0)] = (
        Field(
            default=0,
            description='Filament to print outer walls.\n"Default" uses the active object/part filament.',
        )
    )
    outer_wall_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for outer walls.\n\nThe actual outer wall flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    outer_wall_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=9.0, description="Jerk of outer walls."
    )
    outer_wall_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of outer wall. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    outer_wall_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=60.0,
        description="Speed of outer wall which is outermost and visible. It's used to be slower than inner wall speed to get better quality.",
    )
    overhang_1_4_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = 0.0
    overhang_2_4_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = 0.0
    overhang_3_4_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = 0.0
    overhang_4_4_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = 0.0
    overhang_fan_speed: list[Annotated[int, Field(ge=0.0, le=100.0)]] = Field(
        default=[100],
        description="Use this part cooling fan speed when printing bridges or overhang walls with an overhang threshold that exceeds the value set in the 'Overhangs cooling threshold' parameter above. Increasing the cooling specifically for overhangs and bridges can improve the overall print quality of these features.\n\nPlease note, this fan speed is clamped on the lower end by the minimum fan speed threshold set above. It is also adjusted upwards up to the maximum fan speed threshold when the minimum layer time threshold is not met.",
    )
    overhang_fan_threshold: list[
        Literal["0%", "10%", "25%", "50%", "75%", "95%"]
    ] = Field(
        default=["95%"],
        description="When the overhang exceeds this specified threshold, force the cooling fan to run at the 'Overhang Fan Speed' set below. This threshold is expressed as a percentage, indicating the portion of each line's width that is unsupported by the layer beneath it. Setting this value to 0% forces the cooling fan to run for all outer walls, regardless of the overhang degree.",
    )
    overhang_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for overhangs.\n\nThe actual overhang flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    overhang_reverse: bool = Field(
        default=False,
        description="Extrude perimeters that have a part over an overhang in the reverse direction on even layers. This alternating pattern can drastically improve steep overhangs.\n\nThis setting can also help reduce part warping due to the reduction of stresses in the part walls.",
    )
    overhang_reverse_internal_only: bool = Field(
        default=False,
        description="Apply the reverse perimeters logic only on internal perimeters.\n\nThis setting greatly reduces part stresses as they are now distributed in alternating directions. This should reduce part warping while also maintaining external wall quality. This feature can be very useful for warp prone material, like ABS/ASA, and also for elastic filaments, like TPU and Silk PLA. It can also help reduce warping on floating regions over supports.\n\nFor this setting to be the most effective, it is recommended to set the Reverse Threshold to 0 so that all internal walls print in alternating directions on even layers irrespective of their overhang degree.",
    )
    overhang_reverse_threshold: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="Number of mm the overhang need to be for the reversal to be considered useful. Can be a % of the perimeter width.\nValue 0 enables reversal on every even layers regardless.\nWhen Detect overhang wall is not enabled, this option is ignored and reversal happens on every even layers regardless.",
    )
    pad_around_object: bool = False
    pad_around_object_everywhere: bool = False
    pad_brim_size: Annotated[float, Field(ge=0.0, le=30.0)] = 1.6
    pad_enable: bool = True
    pad_max_merge_distance: Annotated[float, Field(ge=0.0)] = 50.0
    pad_object_connector_penetration: Annotated[float, Field(ge=0.0)] = 0.3
    pad_object_connector_stride: Annotated[float, Field(ge=0.0)] = 10.0
    pad_object_connector_width: Annotated[float, Field(ge=0.0)] = 0.5
    pad_object_gap: Annotated[float, Field(ge=0.0, le=10.0)] = 1.0
    pad_wall_height: Annotated[float, Field(ge=0.0, le=30.0)] = 0.0
    pad_wall_slope: Annotated[float, Field(ge=45.0, le=90.0)] = 90.0
    pad_wall_thickness: Annotated[float, Field(ge=0.0, le=30.0)] = 2.0
    parallel_printheads_bed_exclude_areas: list[str] = Field(
        default=[],
        description="Ordered list of bed exclude areas by parallel printhead count. Item 1 applies to one printhead, item 2 to two printheads, and so on. Leave an item empty for no excluded area.",
    )
    parallel_printheads_count: Annotated[int, Field(ge=1.0, le=4.0)] = Field(
        default=1,
        description="Set the number of parallel printheads for machines like OrangeStorm Giga printer.",
    )
    parking_pos_retraction: Annotated[float, Field(ge=0.0)] = Field(
        default=92.0,
        description="Distance of the extruder tip from the position where the filament is parked when unloaded. This should match the value in printer firmware.",
    )
    part_cooling_fan_min_pwm: Annotated[int, Field(ge=0.0, le=100.0)] = Field(
        default=0,
        description="Some part-cooling fans cannot start spinning when commanded below a certain PWM duty cycle. When set above 0, any non-zero part-cooling fan command will be raised to at least this percentage so the fan reliably starts. A fan command of 0 (fan off) is always honoured exactly. This clamp is applied after every other fan calculation (first-layer ramp, layer-time interpolation, overhang/bridge/support-interface/ironing overrides), so scaling still operates within the range [this value, 100%].\nIf your firmware already disables the fan below a threshold (for example Klipper's [fan] off_below: 0.10 shuts the fan off whenever the commanded duty cycle is below 10%), this option and the firmware threshold should ideally be set to the same value. Matching them (e.g. off_below: 0.10 in Klipper and 10% here) guarantees the slicer never emits a non-zero value that the firmware would silently drop, and the fan never receives a value below the one you know it can actually spool at.\nSet to 0 to deactivate.",
    )
    pellet_flow_coefficient: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.4157],
        description="Pellet flow coefficient is empirically derived and allows for volume calculation for pellet printers.\n\nInternally it is converted to filament_diameter. All other volume calculations remain the same.\n\nfilament_diameter = sqrt( (4 * pellet_flow_coefficient) / PI )",
    )
    pellet_modded_printer: bool = Field(
        default=False,
        description="Enable this option if your printer uses pellets instead of filaments.",
    )
    physical_extruder_map: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(
        default=[0],
        description="Map the logical extruder to physical extruder.",
    )
    post_process: list[str] = Field(
        default=[],
        description="If you want to process the output G-code through custom scripts, just list their absolute paths here. Separate multiple scripts with a semicolon. Scripts will be passed the absolute path to the G-code file as the first argument, and they can access the Orca Slicer config settings by reading environment variables.",
    )
    precise_outer_wall: bool = Field(
        default=True,
        description="Improve shell precision by adjusting outer wall spacing. This also improves layer consistency. NOTE: This option will be ignored for outer-inner or inner-outer-inner wall sequences.",
    )
    precise_z_height: bool = Field(
        default=False,
        description="Enable this to get precise Z height of object after slicing. It will get the precise object height by fine-tuning the layer heights of the last few layers. Note that this is an experimental parameter.",
    )
    preferred_orientation: Annotated[float, Field(ge=-360.0, le=360.0)] = Field(
        default=0.0,
        description="Automatically orient STL files on the Z axis upon initial import.",
    )
    preheat_steps: Annotated[int, Field(ge=1.0, le=10.0)] = Field(
        default=1,
        description="Insert multiple preheat commands (e.g. M104.1). Only useful for Prusa XL. For other printers, please set it to 1.",
    )
    preheat_time: Annotated[float, Field(ge=0.0, le=120.0)] = Field(
        default=30.0,
        description="To reduce the waiting time after tool change, Orca can preheat the next tool while the current tool is still in use. This setting specifies the time in seconds to preheat the next tool. Orca will insert a M104 command to preheat the tool in advance.",
    )
    preset_name: str = ""
    preset_names: list[str] = Field(
        default=[],
        description="Names of presets related to the physical printer.",
    )
    pressure_advance: list[Annotated[float, Field(le=2.0)]] = Field(
        default=[0.02],
        description="Pressure advance (Klipper) AKA Linear advance factor (Marlin).",
    )
    prime_tower_brim_width: Annotated[float, Field(ge=-1.0)] = Field(
        default=3.0,
        description="Brim width of prime tower, negative number means auto calculated width based on the height of prime tower.",
    )
    prime_tower_enable_framework: bool = Field(
        default=False,
        description="Enable internal ribs to increase the stability of the prime tower.",
    )
    prime_tower_flat_ironing: bool = False
    prime_tower_infill_gap: Annotated[float, Field(ge=100.0)] = Field(
        default=150.0, description="Infill gap."
    )
    prime_tower_skip_points: bool = Field(
        default=True,
        description="The wall of prime tower will skip the start points of wipe path.",
    )
    prime_tower_width: Annotated[float, Field(ge=2.0)] = Field(
        default=60.0, description="Width of the prime tower."
    )
    prime_volume: Annotated[float, Field(ge=1.0)] = Field(
        default=45.0,
        description="The volume of material to prime extruder on tower.",
    )
    print_compatible_printers: list[str] = Field(default=[])
    print_extruder_id: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1], description="Print extruder id.")
    print_extruder_variant: list[str] = Field(
        default=["Direct Drive Standard"],
        description="Print's extruder variant.",
    )
    print_flow_ratio: Annotated[
        float, Field(ge=0.009999999776482582, le=2.0)
    ] = Field(
        default=1.0,
        description="The material may have volumetric change after switching between molten and crystalline states. This setting changes all extrusion flow of this filament in G-code proportionally. The recommended value range is between 0.95 and 1.05. You may be able to tune this value to get a nice flat surface if there is slight overflow or underflow.\n\nThe final object flow ratio is this value multiplied by the filament flow ratio.",
    )
    print_host: str = Field(
        default="",
        description="Orca Slicer can upload G-code files to a printer host. This field should contain the hostname, IP address or URL of the printer host instance. Print host behind HAProxy with basic auth enabled can be accessed by putting the user name and password into the URL in the following format: https://username:password@your-octopi-address/",
    )
    print_host_webui: str = Field(
        default="",
        description="Specify the URL of your device user interface if it's not same as print_host.",
    )
    print_order: Literal["as_obj_list", "default"] = Field(
        default="default", description="Print order within a single layer."
    )
    print_sequence: Literal["by layer", "by object"] = Field(
        default="by layer",
        description="Print sequence, layer by layer or object by object.",
    )
    print_settings_id: str = ""
    printable_area: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(default=[(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)])
    printable_height: Annotated[float, Field(ge=0.0, le=214700.0)] = Field(
        default=100.0,
        description="Maximum printable height which is limited by mechanism of printer.",
    )
    printer_agent: str = Field(
        default="",
        description="Select the network agent implementation for printer communication.",
    )
    printer_extruder_id: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1], description="Printer extruder id.")
    printer_extruder_variant: list[str] = Field(
        default=["Direct Drive Standard"],
        description="Printer's extruder variant.",
    )
    printer_model: str = Field(default="", description="Type of the printer.")
    printer_notes: str = Field(
        default="",
        description="You can put your notes regarding the printer here.",
    )
    printer_settings_id: str = ""
    printer_structure: Literal["corexy", "delta", "hbot", "i3", "undefine"] = (
        Field(
            default="undefine",
            description="The physical arrangement and components of a printing device.",
        )
    )
    printer_technology: Literal["FFF", "SLA"] = "FFF"
    printer_variant: str = ""
    printhost_apikey: str = Field(
        default="",
        description="Orca Slicer can upload G-code files to a printer host. This field should contain the API Key or the password required for authentication.",
    )
    printhost_authorization_type: Literal["key", "user"] = "key"
    printhost_cafile: str = Field(
        default="",
        description="Custom CA certificate file can be specified for HTTPS OctoPrint connections, in crt/pem format. If left blank, the default OS CA certificate repository is used.",
    )
    printhost_password: str = ""
    printhost_port: str = Field(default="", description="Name of the printer.")
    printhost_ssl_ignore_revoke: bool = Field(
        default=False,
        description="Ignore HTTPS certificate revocation checks in case of missing or offline distribution points. One may want to enable this option for self signed certificates if connection fails.",
    )
    printhost_user: str = ""
    printing_by_object_gcode: str = Field(
        default="",
        description="Insert G-code between objects. This parameter will only come into effect when you print your models object by object.",
    )
    process_change_extrusion_role_gcode: str = Field(
        default="",
        description="This G-code is inserted when the extrusion role is changed. It runs after the machine and filament extrusion role G-code.",
    )
    purge_in_prime_tower: bool = Field(
        default=True, description="Purge remaining filament into prime tower."
    )
    raft_contact_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=0.1,
        description="Z gap between raft and object. If Support Top Z Distance is 0, this value is ignored and the object is printed in direct contact with the raft (no gap).",
    )
    raft_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=1.5, description="Expand all raft layers in XY plane."
    )
    raft_first_layer_density: Annotated[float, Field(ge=10.0, le=100.0)] = (
        Field(
            default=90.0,
            description="Density of the first raft or support layer.",
        )
    )
    raft_first_layer_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=2.0,
        description="Expand the first raft or support layer to improve bed plate adhesion.",
    )
    raft_layers: Annotated[int, Field(ge=0.0, le=100.0)] = Field(
        default=0,
        description="Object will be raised by this number of support layers. Use this function to avoid warping when printing ABS.",
    )
    reduce_crossing_wall: bool = Field(
        default=False,
        description="Detour to avoid traveling across walls, which may cause blobs on the surface.",
    )
    reduce_fan_stop_start_freq: list[bool] = Field(
        default=[False],
        description="Enabling this setting means that the part cooling fan will never stop completely and will run at least at minimum speed to reduce the frequency of starting and stopping.",
    )
    reduce_infill_retraction: bool = Field(
        default=False,
        description="Don't retract when the travel is entirely within an infill area. That means the oozing can't been seen. This can reduce times of retraction for complex model and save printing time, but make slicing and G-code generating slower. Note that z-hop is also not performed in areas where retraction is skipped.",
    )
    relative_bridge_angle: bool = Field(
        default=False,
        description="When enabled, the bridge angle values are added to the automatically calculated bridge direction instead of overriding it.",
    )
    relative_correction: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0, 1.0]
    )
    relative_correction_x: Annotated[float, Field(ge=0.0)] = 1.0
    relative_correction_y: Annotated[float, Field(ge=0.0)] = 1.0
    relative_correction_z: Annotated[float, Field(ge=0.0)] = 1.0
    required_nozzle_HRC: list[Annotated[int, Field(ge=0.0, le=500.0)]] = Field(
        default=[0],
        description="Minimum HRC of nozzle required to print the filament. Zero means no checking of nozzle's HRC.",
    )
    resolution: Annotated[float, Field(ge=0.0)] = Field(
        default=0.01,
        description="The G-code path is generated after simplifying the contour of models to avoid too many points and G-code lines. Smaller value means higher resolution and more time to slice.",
    )
    resonance_avoidance: bool = Field(
        default=False,
        description="By reducing the speed of the outer wall to avoid the resonance zone of the printer, ringing on the surface of the model are avoided.\nPlease turn this option off when testing ringing.",
    )
    retract_before_wipe: list[float] = Field(
        default=[100.0],
        description="The length of fast retraction before wipe, relative to retraction length.",
    )
    retract_length_toolchange: list[float] = Field(default=[10.0])
    retract_lift_above: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place above the specified absolute Z.",
    )
    retract_lift_below: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="If you set this to a positive value, Z lift will only take place below the specified absolute Z.",
    )
    retract_lift_enforce: list[
        Literal["All Surfaces", "Bottom Only", "Top Only", "Top and Bottom"]
    ] = Field(
        default=["All Surfaces"],
        description="Enforce Z-Hop behavior. This setting is impacted by the above settings (Only lift Z above/below).",
    )
    retract_restart_extra: list[float] = Field(
        default=[0.0],
        description="When the retraction is compensated after the travel move, the extruder will push this additional amount of filament. This setting is rarely needed.",
    )
    retract_restart_extra_toolchange: list[float] = Field(
        default=[0.0],
        description="When the retraction is compensated after changing tool, the extruder will push this additional amount of filament.",
    )
    retract_when_changing_layer: list[bool] = Field(
        default=[False], description="Force a retraction when changes layer."
    )
    retraction_distances_when_cut: list[
        Annotated[float, Field(ge=10.0, le=18.0)]
    ] = Field(
        default=[18.0],
        description="Experimental feature: Retraction length before cutting off during filament change.",
    )
    retraction_distances_when_ec: list[
        (Annotated[float, Field(ge=0.0, le=10.0)]) | None
    ] = Field(default=[10.0])
    retraction_length: list[float] = Field(
        default=[0.8],
        description="Some amount of material in extruder is pulled back to avoid ooze during long travel. Set zero to disable retraction.",
    )
    retraction_minimum_travel: list[float] = Field(
        default=[2.0],
        description="Only trigger retraction when the travel distance is longer than this threshold.",
    )
    retraction_speed: list[float] = Field(
        default=[30.0],
        description="Speed for retracting filament from the nozzle.",
    )
    role_based_wipe_speed: bool = Field(
        default=True,
        description="The wipe speed is determined by the speed of the current extrusion role. e.g. if a wipe action is executed immediately following an outer wall extrusion, the speed of the outer wall extrusion will be utilized for the wipe action.",
    )
    scan_first_layer: bool = Field(
        default=False,
        description="Enable this to enable the camera on printer to check the quality of first layer.",
    )
    scarf_angle_threshold: Annotated[int, Field(ge=0.0, le=180.0)] = Field(
        default=155,
        description="This option sets the threshold angle for applying a conditional scarf joint seam.\nIf the maximum angle within the perimeter loop exceeds this value (indicating the absence of sharp corners), a scarf joint seam will be used. The default value is 155°.",
    )
    scarf_joint_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for scarf joints.",
    )
    scarf_joint_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="This option sets the printing speed for scarf joints. It is recommended to print scarf joints at a slow speed (less than 100 mm/s). It's also advisable to enable 'Extrusion rate smoothing' if the set speed varies significantly from the speed of the outer or inner walls. If the speed specified here is higher than the speed of the outer or inner walls, the printer will default to the slower of the two speeds. When specified as a percentage (e.g., 80%), the speed is calculated based on the respective outer or inner wall speed. The default value is set to 100%.",
    )
    scarf_overhang_threshold: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="This option determines the overhang threshold for the application of scarf joint seams. If the unsupported portion of the perimeter is less than this threshold, scarf joint seams will be applied. The default threshold is set at 40% of the external wall's width. Due to performance considerations, the degree of overhang is estimated.",
    )
    seam_gap: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="10%",
        description="In order to reduce the visibility of the seam in a closed loop extrusion, the loop is interrupted and shortened by a specified amount.\nThis amount can be specified in millimeters or as a percentage of the current extruder diameter. The default value for this parameter is 10%.",
    )
    seam_position: Literal[
        "aligned", "aligned_back", "back", "nearest", "random"
    ] = Field(
        default="aligned",
        description="The start position to print each part of outer wall.",
    )
    seam_slope_conditional: bool = Field(
        default=False,
        description="Apply scarf joints only to smooth perimeters where traditional seams do not conceal the seams at sharp corners effectively.",
    )
    seam_slope_entire_loop: bool = Field(
        default=False,
        description="The scarf extends to the entire length of the wall.",
    )
    seam_slope_inner_walls: bool = Field(
        default=False, description="Use scarf joint for inner walls as well."
    )
    seam_slope_min_length: Annotated[float, Field(ge=0.0)] = Field(
        default=20.0,
        description="Length of the scarf. Setting this parameter to zero effectively disables the scarf.",
    )
    seam_slope_start_height: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Start height of the scarf.\nThis amount can be specified in millimeters or as a percentage of the current layer height. The default value for this parameter is 0.",
    )
    seam_slope_steps: Annotated[int, Field(ge=1.0, le=2147483647.0)] = Field(
        default=10, description="Minimum number of segments of each scarf."
    )
    seam_slope_type: Literal["all", "external", "none"] = Field(
        default="none",
        description="Use scarf joint to minimize seam visibility and increase seam strength.",
    )
    set_other_flow_ratios: bool = Field(
        default=False,
        description="Change flow ratios for other extrusion path types.",
    )
    silent_mode: bool = Field(
        default=False,
        description="Whether the machine supports silent mode in which machine use lower acceleration to print.",
    )
    single_extruder_multi_material: bool = Field(
        default=True, description="Use single nozzle to print multi filament."
    )
    single_extruder_multi_material_priming: bool = Field(
        default=False,
        description="If enabled, all printing extruders will be primed at the front edge of the print bed at the start of the print.",
    )
    single_loop_draft_shield: bool = Field(
        default=False,
        description="Limits the skirt/draft shield loops to one wall after the first layer. This is useful, on occasion, to conserve filament but may cause the draft shield/skirt to warp / crack.",
    )
    skeleton_infill_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=25.0,
        description="The remaining part of the model contour after removing a certain depth from the surface is called the skeleton. This parameter is used to adjust the density of this section. When two regions have the same sparse infill settings but different skeleton densities, their skeleton areas will develop overlapping sections. Default is as same as infill density.",
    )
    skeleton_infill_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Adjust the line width of the selected skeleton paths.",
    )
    skin_infill_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=25.0,
        description="The portion of the model's outer surface within a certain depth range is called the skin. This parameter is used to adjust the density of this section. When two regions have the same sparse infill settings but different skin densities, this area will not be split into two separate regions. Default is as same as infill density.",
    )
    skin_infill_depth: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=2.0, description="The parameter sets the depth of skin."
    )
    skin_infill_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Adjust the line width of the selected skin paths.",
    )
    skirt_distance: Annotated[float, Field(ge=0.0, le=60.0)] = Field(
        default=2.0,
        description="The distance from the skirt to the brim or the object.",
    )
    skirt_height: Annotated[int, Field(ge=-2147483648.0, le=10000.0)] = Field(
        default=1,
        description="How many layers of skirt. Usually only one layer.",
    )
    skirt_loops: Annotated[int, Field(ge=0.0, le=10.0)] = Field(
        default=1,
        description="Number of loops for the skirt. Zero means disabling skirt.",
    )
    skirt_speed: Annotated[float, Field(ge=0.0)] = Field(
        default=50.0,
        description="Speed of skirt, in mm/s. Zero means use default layer extrusion speed.",
    )
    skirt_start_angle: Annotated[float, Field(ge=-180.0, le=180.0)] = Field(
        default=-135.0,
        description="Angle from the object center to skirt start point. Zero is the most right position, counter clockwise is positive angle.",
    )
    skirt_type: Literal["combined", "perobject"] = Field(
        default="combined",
        description="Combined - single skirt for all objects, Per object - individual object skirt.",
    )
    sla_material_settings_id: str = ""
    sla_print_settings_id: str = ""
    slice_closing_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=0.049,
        description="Cracks smaller than 2x gap closing radius are being filled during the triangle mesh slicing. The gap closing operation may reduce the final print resolution, therefore it is advisable to keep the value reasonably low.",
    )
    slicing_mode: Literal["close_holes", "even_odd", "regular"] = Field(
        default="regular",
        description='Use "Even-odd" for 3DLabPrint airplane models. Use "Close holes" to close all holes in the model.',
    )
    slow_down_for_layer_cooling: list[bool] = Field(
        default=[True],
        description='Enable this option to slow printing speed down to make the final layer time not shorter than the layer time threshold in "Max fan speed threshold", so that layer can be cooled for longer time. This can improve the cooling quality for needle and small details.',
    )
    slow_down_layer_time: list[Annotated[float, Field(ge=0.0, le=1000.0)]] = (
        Field(
            default=[5.0],
            description="The printing speed in exported G-code will be slowed down when the estimated layer time is shorter than this value in order to get better cooling for these layers.",
        )
    )
    slow_down_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description="The first few layers are printed slower than normal. The speed is gradually increased in a linear fashion over the specified number of layers.",
    )
    slow_down_min_speed: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0],
        description="The minimum print speed to which the printer slows down to maintain the minimum layer time defined above when the slowdown for better layer cooling is enabled.",
    )
    slow_tilt_time: Annotated[float, Field(ge=0.0)] = 8.0
    slowdown_for_curled_perimeters: bool = Field(
        default=False,
        description="Enable this option to slow down printing in areas where perimeters may have curled upwards.\nFor example, additional slowdown will be applied when printing overhangs on sharp corners like the front of the Benchy hull, reducing curling which compounds over multiple layers.\n\nIt is generally recommended to have this option switched on unless your printer cooling is powerful enough or the print speed is slow enough that perimeter curling does not happen. \nIf printing with a high external perimeter speed, this parameter may introduce wall artifacts when slowing down, due to the potentially large variance in print speeds causing the extruder to be unable to keep up with the requested flow change.\nRoot cause of these artifacts is most likely PA tuning being slightly off, especially when combined with a high PA smooth time.\n\nRecommendations when enabling this option:\n1. Reduce Pressure Advance smooth time to 0.015 - 0.02 so the extruder reacts quickly to the speed changes.\n2. Increase the minimum print speeds to limit the magnitude of the slowdown and reduce the variance between fast and slow segments.\n3. If artifacts still appear, enable Extrusion Rate Smoothing (ERS) to further smooth the flow transitions.\n\nNote: When this option is enabled, overhang perimeters are treated like overhangs, meaning the overhang speed is applied even if the overhanging perimeter is part of a bridge.\nFor example, when the perimeters are 100% overhanging, with no wall supporting them from underneath, the 100% overhang speed will be applied.",
    )
    small_area_infill_flow_compensation: bool = Field(
        default=False,
        description="Enable flow compensation for small infill areas.",
    )
    small_area_infill_flow_compensation_model: list[str] = Field(
        default=[
            "0,0",
            "\n0.2,0.4444",
            "\n0.4,0.6145",
            "\n0.6,0.7059",
            "\n0.8,0.7619",
            "\n1.5,0.8571",
            "\n2,0.8889",
            "\n3,0.9231",
            "\n5,0.9520",
            "\n10,1",
        ],
        description='Flow Compensation Model, used to adjust the flow for small infill areas. The model is expressed as a comma separated pair of values for extrusion length and flow correction factor. Each pair is on a separate line, followed by a semicolon, in the following format: "1.234, 5.678;"',
    )
    small_perimeter_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="This separate setting will affect the speed of perimeters having radius <= small_perimeter_threshold (usually holes). If expressed as percentage (for example: 80%) it will be calculated on the outer wall speed setting above. Set to zero for auto.",
    )
    small_perimeter_threshold: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This sets the threshold for small perimeter length. Default threshold is 0mm.",
    )
    solid_infill_direction: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=45.0,
        description="Angle for solid infill pattern, which controls the start or main direction of line.",
    )
    solid_infill_rotate_template: str = Field(
        default="",
        description="This parameter adds a rotation of solid infill direction to each layer according to the specified template. The template is a comma-separated list of angles in degrees, e.g. '0,90'. The first angle is applied to the first layer, the second angle to the second layer, and so on. If there are more layers than angles, the angles will be repeated. Note that not all solid infill patterns support rotation.",
    )
    sparse_infill_acceleration: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="100%",
        description="Acceleration of sparse infill. If the value is expressed as a percentage (e.g. 100%), it will be calculated based on the default acceleration.",
    )
    sparse_infill_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=20.0,
        description="Density of internal sparse infill, 100% turns all sparse infill into solid infill and internal solid infill pattern will be used.",
    )
    sparse_infill_filament_id: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description='Filament to print internal sparse infill.\n"Default" uses the active object/part filament.',
    )
    sparse_infill_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for sparse infill.\n\nThe actual sparse infill flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    sparse_infill_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of internal sparse infill. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    sparse_infill_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="crosshatch",
        description="Line pattern for internal sparse infill.",
    )
    sparse_infill_rotate_template: str = Field(
        default="",
        description="Rotate the sparse infill direction per layer using a template of angles. Enter comma-separated degrees (e.g., '0,30,60,90'). Angles are applied in order by layer and repeat when the list ends. Advanced syntax is supported: '+5' rotates +5° every layer; '+5#5' rotates +5° every 5 layers. See the Wiki for details. When a template is set, the standard infill direction setting is ignored. Note: some infill patterns (e.g., Gyroid) control rotation themselves; use with care.",
    )
    sparse_infill_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=100.0, description="Speed of internal sparse infill."
    )
    spiral_finishing_flow_ratio: Annotated[float, Field(ge=0.0, le=1.0)] = (
        Field(
            default=0.0,
            description="Sets the finishing flow ratio while ending the spiral. Normally the spiral transition scales the flow ratio from 100% to 0% during the last loop which can in some cases lead to under extrusion at the end of the spiral.",
        )
    )
    spiral_mode: bool = Field(
        default=False,
        description="Spiralize smooths out the Z moves of the outer contour. And turns a solid model into a single walled print with solid bottom layers. The final generated model has no seam.",
    )
    spiral_mode_max_xy_smoothing: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="200%",
        description="Maximum distance to move points in XY to try to achieve a smooth spiral. If expressed as a %, it will be computed over nozzle diameter.",
    )
    spiral_mode_smooth: bool = Field(
        default=False,
        description="Smooth Spiral smooths out X and Y moves as well, resulting in no visible seam at all, even in the XY directions on walls that are not vertical.",
    )
    spiral_starting_flow_ratio: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.0,
        description="Sets the starting flow ratio while transitioning from the last bottom layer to the spiral. Normally the spiral transition scales the flow ratio from 0% to 100% during the first loop which can in some cases lead to under extrusion at the start of the spiral.",
    )
    staggered_inner_seams: bool = Field(
        default=False,
        description="This option causes the inner seams to be shifted backwards based on their depth, forming a zigzag pattern.",
    )
    standby_temperature_delta: Annotated[int, Field(ge=-1500.0, le=1500.0)] = (
        Field(
            default=-5,
            description="Temperature difference to be applied when an extruder is not active. The value is not used when 'idle_temperature' in filament settings is set to non-zero value.",
        )
    )
    start_end_points: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(
        default=[(30.0, -3.0), (54.0, 245.0)],
        description="The start and end points which is from cutter area to garbage can.",
    )
    supertack_plate_temp: list[Annotated[int, Field(ge=0.0, le=120.0)]] = Field(
        default=[35],
        description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the Cool Plate SuperTack.",
    )
    supertack_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[35],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the Cool Plate SuperTack.",
    )
    support_air_filtration: bool = Field(
        default=True,
        description="Enable this if printer support air filtration\nG-code command: M106 P3 S(0-255)",
    )
    support_angle: Annotated[float, Field(ge=0.0, le=359.0)] = Field(
        default=0.0,
        description="Use this setting to rotate the support pattern on the horizontal plane.",
    )
    support_base_diameter: Annotated[float, Field(ge=0.0, le=30.0)] = 4.0
    support_base_height: Annotated[float, Field(ge=0.0)] = 1.0
    support_base_pattern: Literal[
        "default",
        "hollow",
        "honeycomb",
        "lightning",
        "rectilinear",
        "rectilinear-grid",
    ] = Field(
        default="default",
        description="Line pattern of support.\n\nThe Default option for Tree supports is Hollow, which means no base pattern. For other support types, the Default option is the Rectilinear pattern.\n\nNOTE: For Organic supports, the two walls are supported only with the Hollow/Default base pattern. The Lightning base pattern is supported only by Tree Slim/Strong/Hybrid supports. For the other support types, the Rectilinear will be used instead of Lightning.",
    )
    support_base_pattern_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=2.5, description="Spacing between support lines."
    )
    support_base_safety_distance: Annotated[float, Field(ge=0.0, le=10.0)] = 1.0
    support_bottom_interface_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.5,
        description="Spacing of bottom interface lines. Zero means solid interface.",
    )
    support_bottom_z_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="Z gap between the object and the support bottom. If Support Top Z Distance is 0 and the bottom has interface layers, this value is ignored and the support is printed in direct contact with the object (no gap).",
    )
    support_buildplate_only: bool = False
    support_chamber_temp_control: bool = Field(
        default=True,
        description="This option is enabled if machine support controlling chamber temperature\nG-code command: M141 S(0-255)",
    )
    support_critical_angle: Annotated[float, Field(ge=0.0, le=90.0)] = 45.0
    support_critical_regions_only: bool = Field(
        default=False,
        description="Only create support for critical regions including sharp tail, cantilever, etc.",
    )
    support_expansion: float = Field(
        default=0.0,
        description="Expand (+) or shrink (-) the horizontal span of normal support.",
    )
    support_filament: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description='Filament to print support base and raft.\n"Default" means no specific filament for support and current filament is used.',
    )
    support_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for support.\n\nThe actual support flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
    )
    support_head_front_diameter: Annotated[float, Field(ge=0.0)] = 0.4
    support_head_penetration: Annotated[float, Field(ge=0.0)] = 0.2
    support_head_width: Annotated[float, Field(ge=0.0, le=20.0)] = 1.0
    support_interface_bottom_layers: Annotated[
        int, Field(ge=-1.0, le=2147483647.0)
    ] = Field(default=0, description="Number of bottom interface layers.")
    support_interface_filament: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description='Filament to print support interface.\n"Default" means no specific filament for support interface and current filament is used.',
    )
    support_interface_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = (
        Field(
            default=1.0,
            description="This factor affects the amount of material for the support interface.\n\nThe actual support interface flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.",
        )
    )
    support_interface_loop_pattern: bool = Field(
        default=False,
        description="Cover the top contact layer of the supports with loops. Disabled by default.",
    )
    support_interface_not_for_body: bool = Field(
        default=True,
        description="Avoid using support interface filament to print support base if possible.",
    )
    support_interface_pattern: Literal[
        "auto", "concentric", "grid", "rectilinear", "rectilinear_interlaced"
    ] = Field(
        default="auto",
        description="Line pattern of support interface. Default pattern for non-soluble support interface is Rectilinear, while default pattern for soluble support interface is Concentric.",
    )
    support_interface_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.5,
        description="Spacing of interface lines. Zero means solid interface.\nForce using solid interface when support ironing is enabled.",
    )
    support_interface_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=80.0, description="Speed of support interface."
    )
    support_interface_top_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(default=3, description="Number of top interface layers.")
    support_ironing: bool = Field(
        default=False,
        description="Ironing is using small flow to print on same height of support interface again to make it more smooth. This setting controls whether support interface being ironed. When enabled, support interface will be extruded as solid too.",
    )
    support_ironing_flow: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=10.0,
        description="The amount of material to extrude during ironing. Relative to flow of normal support interface layer height. Too high value results in overextrusion on the surface.",
    )
    support_ironing_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="rectilinear",
        description="The pattern that will be used when ironing.",
    )
    support_ironing_spacing: Annotated[float, Field(ge=0.0, le=1.0)] = Field(
        default=0.1, description="The distance between the lines of ironing."
    )
    support_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width of support. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    support_material_interface_fan_speed: list[
        Annotated[int, Field(ge=-1.0, le=100.0)]
    ] = Field(
        default=[-1],
        description="This part cooling fan speed is applied when printing support interfaces. Setting this parameter to a higher than regular speed reduces the layer binding strength between supports and the supported part, making them easier to separate.\nSet to -1 to disable it.\nThis setting is overridden by disable_fan_first_layers.",
    )
    support_max_bridge_length: Annotated[float, Field(ge=0.0)] = 15.0
    support_max_bridges_on_pillar: Annotated[int, Field(ge=0.0, le=50.0)] = 3
    support_max_pillar_link_distance: Annotated[float, Field(ge=0.0)] = 10.0
    support_multi_bed_types: bool = Field(
        default=False,
        description="Enable this option if you want to use multiple bed types.",
    )
    support_object_elevation: Annotated[float, Field(ge=0.0, le=150.0)] = 5.0
    support_object_first_layer_gap: Annotated[float, Field(ge=0.0, le=10.0)] = (
        Field(
            default=0.2,
            description="XY separation between an object and its support at the first layer.",
        )
    )
    support_object_skip_flush: bool = False
    support_object_xy_distance: Annotated[float, Field(ge=0.0, le=10.0)] = (
        Field(
            default=0.35,
            description="XY separation between an object and its support.",
        )
    )
    support_on_build_plate_only: bool = Field(
        default=False,
        description="Don't create support on model surface, only on build plate.",
    )
    support_parallel_printheads: bool = Field(
        default=False,
        description="Enable printer settings for machines that can use multiple printheads in parallel.",
    )
    support_pillar_connection_mode: Literal["cross", "dynamic", "zigzag"] = (
        "dynamic"
    )
    support_pillar_diameter: Annotated[float, Field(ge=0.0, le=15.0)] = 1.0
    support_pillar_widening_factor: Annotated[float, Field(ge=0.0, le=1.0)] = (
        0.0
    )
    support_points_density_relative: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = 100
    support_points_minimal_distance: Annotated[float, Field(ge=0.0)] = 1.0
    support_remove_small_overhang: bool = Field(
        default=True,
        description="Ignore small overhangs that possibly don't require support.",
    )
    support_small_pillar_diameter_percent: Annotated[
        float, Field(ge=1.0, le=100.0)
    ] = 50.0
    support_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=80.0, description="Speed of support."
    )
    support_style: Literal[
        "default",
        "grid",
        "organic",
        "snug",
        "tree_hybrid",
        "tree_slim",
        "tree_strong",
    ] = Field(
        default="default",
        description="Style and shape of the support. For normal support, projecting the supports into a regular grid will create more stable supports (default), while snug support towers will save material and reduce object scarring.\nFor tree support, slim and organic style will merge branches more aggressively and save a lot of material (default organic), while hybrid style will create similar structure to normal support under large flat overhangs.",
    )
    support_threshold_angle: Annotated[int, Field(ge=0.0, le=90.0)] = Field(
        default=30,
        description="Support will be generated for overhangs whose slope angle is below the threshold. The smaller this value is, the steeper the overhang that can be printed without support.\nNote: If set to 0, normal supports use the Threshold overlap instead, while tree supports fall back to a default value of 30.",
    )
    support_threshold_overlap: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="If threshold angle is zero, support will be generated for overhangs whose overlap is below the threshold. The smaller this value is, the steeper the overhang that can be printed without support.",
    )
    support_top_z_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2, description="Z gap between the support's top and object."
    )
    support_type: Literal[
        "normal(auto)", "normal(manual)", "tree(auto)", "tree(manual)"
    ] = Field(
        default="normal(auto)",
        description="Normal (auto) and Tree (auto) are used to generate support automatically. If Normal (manual) or Tree (manual) is selected, only support enforcers are generated.",
    )
    supports_enable: bool = True
    symmetric_infill_y_axis: bool = Field(
        default=False,
        description="If the model has two parts that are symmetric about the Y axis, and you want these parts to have symmetric textures, please click this option on one of the parts.",
    )
    temperature_vitrification: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(
        default=[100],
        description="The material softens at this temperature, so when the bed temperature is equal to or greater than this, it's highly recommended to open the front door and/or remove the upper glass to avoid clogging.",
    )
    template_custom_gcode: str = Field(
        default="", description="This G-code will be used as a custom code."
    )
    textured_cool_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = (
        Field(
            default=[40],
            description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the Textured Cool Plate.",
        )
    )
    textured_cool_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[40],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the Textured Cool Plate.",
    )
    textured_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[45],
        description="Bed temperature for layers except the initial one. A value of 0 means the filament does not support printing on the Textured PEI Plate.",
    )
    textured_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=300.0)]
    ] = Field(
        default=[45],
        description="Bed temperature of the first layer. A value of 0 means the filament does not support printing on the Textured PEI Plate.",
    )
    thick_bridges: bool = Field(
        default=False,
        description="If enabled, bridge extrusion uses a line height equal to the nozzle diameter.\nThis increases bridge strength and reliability, allowing longer spans, but may worsen appearance.\nIf disabled, bridges may look better but are generally reliable only for shorter spans.",
    )
    thick_internal_bridges: bool = Field(
        default=True,
        description="If enabled, internal bridge extrusion uses a line height equal to the nozzle diameter.\nThis increases internal bridge strength and reliability when printed over sparse infill, but may worsen appearance.\nIf disabled, internal bridges may look better but can be less reliable over sparse infill.",
    )
    thumbnails: str = Field(
        default="48x48/PNG,300x300/PNG",
        description='Picture sizes to be stored into a .gcode and .sl1 / .sl1s files, in the following format: "XxY, XxY, ..."',
    )
    thumbnails_format: Literal["BTT_TFT", "COLPIC", "JPG", "PNG", "QOI"] = (
        Field(
            default="PNG",
            description="Format of G-code thumbnails: PNG for best quality, JPG for smallest size, QOI for low memory firmware.",
        )
    )
    time_cost: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="The printer cost per hour."
    )
    time_lapse_gcode: str = ""
    timelapse_type: Literal["0", "1"] = Field(
        default="0",
        description="If smooth or traditional mode is selected, a timelapse video will be generated for each print. After each layer is printed, a snapshot is taken with the chamber camera. All of these snapshots are composed into a timelapse video when printing completes. If smooth mode is selected, the toolhead will move to the excess chute after each layer is printed and then take a snapshot. Since the melt filament may leak from the nozzle during the process of taking a snapshot, a prime tower is required for smooth mode to wipe nozzle.",
    )
    tool_change_on_wipe_tower: bool = Field(
        default=False,
        description="Force the toolhead to travel to the wipe tower before issuing the tool change command (Tx). Only relevant for multi-extruder (multi-toolhead) printers using a Type 2 wipe tower. By default Orca skips the travel on multi-toolhead machines because the firmware handles the head swap, which can result in the Tx command being issued above the printed part. Enable this option if you want the tool change to always be issued above the wipe tower instead.",
    )
    top_bottom_infill_wall_overlap: float = Field(
        default=25.0,
        description="Top solid infill area is enlarged slightly to overlap with wall for better bonding and to minimize the appearance of pinholes where the top infill meets the walls. A value of 25-30% is a good starting point, minimizing the appearance of pinholes. The percentage value is relative to line width of sparse infill.",
    )
    top_shell_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=4,
        description="This is the number of solid layers of top shell, including the top surface layer. When the thickness calculated by this value is thinner than top shell thickness, the top shell layers will be increased.",
    )
    top_shell_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.6,
        description="The number of top solid layers is increased when slicing if the thickness calculated by top shell layers is thinner than this value. This can avoid having too thin shell when layer height is small. 0 means that this setting is disabled and thickness of top shell is absolutely determined by top shell layers.",
    )
    top_solid_infill_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = (
        Field(
            default=1.0,
            description="This factor affects the amount of material for top solid infill. You can decrease it slightly to have smooth surface finish.\n\nThe actual top surface flow used is calculated by multiplying this value with the filament flow ratio, and if set, the object's flow ratio.",
        )
    )
    top_surface_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=500.0,
        description="Acceleration of top surface infill. Using a lower value may improve top surface quality.",
    )
    top_surface_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=100.0,
        description="Density of top surface layer. A value of 100% creates a fully solid, smooth top layer. Reducing this value results in a textured top surface, according to the chosen top surface pattern. A value of 0% will result in only the walls on the top layer being created. Intended for aesthetic or functional purposes, not to fix issues such as over-extrusion.",
    )
    top_surface_filament_id: Annotated[int, Field(ge=0.0, le=2147483647.0)] = (
        Field(
            default=0,
            description='Filament to print top surface.\n"Default" uses the active object/part filament.',
        )
    )
    top_surface_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=9.0, description="Jerk for top surface."
    )
    top_surface_line_width: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default=0.0,
        description="Line width for top surfaces. If expressed as a %, it will be computed over the nozzle diameter.",
    )
    top_surface_pattern: Literal[
        "3dhoneycomb",
        "adaptivecubic",
        "alignedrectilinear",
        "archimedeanchords",
        "concentric",
        "crosshatch",
        "crosszag",
        "cubic",
        "grid",
        "gyroid",
        "hilbertcurve",
        "honeycomb",
        "lateral-honeycomb",
        "lateral-lattice",
        "lightning",
        "line",
        "lockedzag",
        "monotonic",
        "monotonicline",
        "octagramspiral",
        "quartercubic",
        "rectilinear",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonicline",
        description="Line pattern of top surface infill.",
    )
    top_surface_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=100.0, description="Speed of top surface infill which is solid."
    )
    travel_acceleration: Annotated[float, Field(ge=0.0)] = Field(
        default=10000.0, description="Acceleration of travel moves."
    )
    travel_jerk: Annotated[float, Field(ge=0.0)] = Field(
        default=12.0, description="Jerk for travel."
    )
    travel_slope: list[Annotated[float, Field(ge=1.0, le=90.0)]] = Field(
        default=[3.0],
        description="Traveling angle for Slope and Spiral Z-hop type. Setting it to 90° results in Normal Lift.",
    )
    travel_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=120.0,
        description="Speed of travel which is faster and without extrusion.",
    )
    travel_speed_z: Annotated[float, Field(ge=0.0)] = 0.0
    tree_support_angle_slow: Annotated[float, Field(ge=10.0, le=85.0)] = Field(
        default=25.0,
        description="The preferred angle of the branches, when they do not have to avoid the model. Use a lower angle to make them more vertical and more stable. Use a higher angle for branches to merge faster.",
    )
    tree_support_auto_brim: bool = Field(
        default=True,
        description="Enabling this option means the width of the brim for tree support will be automatically calculated.",
    )
    tree_support_branch_angle: Annotated[float, Field(ge=0.0, le=60.0)] = Field(
        default=40.0,
        description="This setting determines the maximum overhang angle that the branches of tree support are allowed to make. If the angle is increased, the branches can be printed more horizontally, allowing them to reach farther.",
    )
    tree_support_branch_angle_organic: Annotated[
        float, Field(ge=0.0, le=60.0)
    ] = Field(
        default=40.0,
        description="This setting determines the maximum overhang angle that the branches of tree support are allowed to make. If the angle is increased, the branches can be printed more horizontally, allowing them to reach farther.",
    )
    tree_support_branch_diameter: Annotated[float, Field(ge=1.0, le=10.0)] = (
        Field(
            default=5.0,
            description="This setting determines the initial diameter of support nodes.",
        )
    )
    tree_support_branch_diameter_angle: Annotated[
        float, Field(ge=0.0, le=15.0)
    ] = Field(
        default=5.0,
        description="The angle of the branches' diameter as they gradually become thicker towards the bottom. An angle of 0 will cause the branches to have uniform thickness over their length. A bit of an angle can increase stability of the organic support.",
    )
    tree_support_branch_diameter_organic: Annotated[
        float, Field(ge=1.0, le=10.0)
    ] = Field(
        default=2.0,
        description="This setting determines the initial diameter of support nodes.",
    )
    tree_support_branch_distance: Annotated[float, Field(ge=1.0, le=10.0)] = (
        Field(
            default=5.0,
            description="This setting determines the distance between neighboring tree support nodes.",
        )
    )
    tree_support_branch_distance_organic: Annotated[
        float, Field(ge=1.0, le=10.0)
    ] = Field(
        default=1.0,
        description="This setting determines the distance between neighboring tree support nodes.",
    )
    tree_support_brim_width: Annotated[float, Field(ge=0.0)] = Field(
        default=3.0,
        description="Distance from tree branch to the outermost brim line.",
    )
    tree_support_tip_diameter: Annotated[
        float, Field(ge=0.10000000149011612, le=100.0)
    ] = Field(
        default=0.8, description="Branch tip diameter for organic supports."
    )
    tree_support_top_rate: Annotated[float, Field(ge=5.0)] = Field(
        default=30.0,
        description="Adjusts the density of the support structure used to generate the tips of the branches. A higher value results in better overhangs but the supports are harder to remove, thus it is recommended to enable top support interfaces instead of a high branch density value if dense interfaces are needed.",
    )
    tree_support_wall_count: Annotated[int, Field(ge=0.0, le=2.0)] = Field(
        default=0,
        description="This setting specifies the count of support walls in the range of [0,2]. 0 means auto.",
    )
    tree_support_with_infill: bool = Field(
        default=False,
        description="This setting specifies whether to add infill inside large hollows of tree support.",
    )
    upward_compatible_machine: list[str] = Field(default=[])
    use_3mf: bool = Field(
        default=False,
        description="Enable this if the printer accepts a 3MF file as the print job. When enabled, Orca Slicer sends the sliced file as a .gcode.3mf, instead of a plain .gcode file.",
    )
    use_firmware_retraction: bool = Field(
        default=False,
        description="This experimental setting uses G10 and G11 commands to have the firmware handle the retraction. This is only supported in recent Marlin.",
    )
    use_relative_e_distances: bool = Field(
        default=True,
        description='Relative extrusion is recommended when using "label_objects" option. Some extruders work better with this option unchecked (absolute extrusion mode). Wipe tower is only compatible with relative mode. It is recommended on most printers. Default is checked.',
    )
    volumetric_speed_coefficients: list[str] = Field(default=[""])
    wall_direction: Literal["ccw", "cw"] = Field(
        default="ccw",
        description="The direction which the contour wall loops are extruded when looking down from the top.\nHoles are printed in the opposite direction to the contour to maintain alignment with layers whose contour polygons are incomplete and change direction, also partially forming the contour of a hole.\n\nThis option will be disabled if spiral vase mode is enabled.",
    )
    wall_distribution_count: Annotated[int, Field(ge=1.0, le=2147483647.0)] = (
        Field(
            default=1,
            description="The number of walls, counted from the center, over which the variation needs to be spread. Lower values mean that the outer walls don't change in width.",
        )
    )
    wall_generator: Literal["arachne", "classic"] = Field(
        default="arachne",
        description="Classic wall generator produces walls with constant extrusion width and for very thin areas is used gap-fill. Arachne engine produces walls with variable extrusion width.",
    )
    wall_loops: Annotated[int, Field(ge=0.0, le=1000.0)] = Field(
        default=2, description="Number of walls of every layer."
    )
    wall_maximum_deviation: Annotated[
        float, Field(ge=0.004999999888241291, le=0.05000000074505806)
    ] = Field(
        default=0.02500000037252903,
        description="The maximum deviation allowed when reducing the resolution for the 'Maximum wall resolution' setting. If you increase this, the print will be less accurate, but the G-Code will be smaller. 'Maximum wall deviation' limits 'Maximum wall resolution', so if the two conflict, 'Maximum wall deviation' takes precedence.",
    )
    wall_maximum_resolution: Annotated[
        float, Field(ge=0.004999999888241291, le=0.5)
    ] = Field(
        default=0.5,
        description="This value determines the smallest wall line segment length in mm. The smaller you set this value, the more accurate and precise the walls will be.",
    )
    wall_sequence: Literal[
        "inner wall/outer wall",
        "inner-outer-inner wall",
        "outer wall/inner wall",
    ] = Field(
        default="inner wall/outer wall",
        description="Print sequence of the internal (inner) and external (outer) walls.\n\nUse Inner/Outer for best overhangs. This is because the overhanging walls can adhere to a neighbouring perimeter while printing. However, this option results in slightly reduced surface quality as the external perimeter is deformed by being squashed to the internal perimeter.\n\nUse Inner/Outer/Inner for the best external surface finish and dimensional accuracy as the external wall is printed undisturbed from an internal perimeter. However, overhang performance will reduce as there is no internal perimeter to print the external wall against. This option requires a minimum of 3 walls to be effective as it prints the internal walls from the 3rd perimeter onwards first, then the external perimeter and, finally, the first internal perimeter. This option is recommended against the Outer/Inner option in most cases.\n\nUse Outer/Inner for the same external wall quality and dimensional accuracy benefits of Inner/Outer/Inner option. However, the Z seams will appear less consistent as the first extrusion of a new layer starts on a visible surface.",
    )
    wall_transition_angle: Annotated[float, Field(ge=1.0, le=59.0)] = Field(
        default=10.0,
        description="When to create transitions between even and odd numbers of walls. A wedge shape with an angle greater than this setting will not have transitions and no walls will be printed in the center to fill the remaining space. Reducing this setting reduces the number and length of these center walls, but may leave gaps or overextrude.",
    )
    wall_transition_filter_deviation: Annotated[float, Field(ge=0.0)] = Field(
        default=25.0,
        description="Prevent transitioning back and forth between one extra wall and one less. This margin extends the range of extrusion widths which follow to [Minimum wall width - margin, 2 * Minimum wall width + margin]. Increasing this margin reduces the number of transitions, which reduces the number of extrusion starts/stops and travel time. However, large extrusion width variation can lead to under- or overextrusion problems. It's expressed as a percentage over nozzle diameter.",
    )
    wall_transition_length: Annotated[float, Field(ge=0.0)] = Field(
        default=100.0,
        description="When transitioning between different numbers of walls as the part becomes thinner, a certain amount of space is allotted to split or join the wall segments. It's expressed as a percentage over nozzle diameter.",
    )
    wipe: list[bool] = Field(
        default=[False],
        description="Move nozzle along the last extrusion path when retracting to clean any leaked material on the nozzle. This can minimize blobs when printing a new part after traveling.",
    )
    wipe_before_external_loop: bool = Field(
        default=False,
        description="To minimize visibility of potential overextrusion at the start of an external perimeter when printing with Outer/Inner or Inner/Outer/Inner wall print order, the de-retraction is performed slightly on the inside from the start of the external perimeter. That way any potential over extrusion is hidden from the outside surface.\n\nThis is useful when printing with Outer/Inner or Inner/Outer/Inner wall print order as in these modes it is more likely an external perimeter is printed immediately after a de-retraction move.",
    )
    wipe_distance: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0],
        description="Describe how long the nozzle will move along the last path when retracting.\n\nDepending on how long the wipe operation lasts, how fast and long the extruder/filament retraction settings are, a retraction move may be needed to retract the remaining filament.\n\nSetting a value in the retract amount before wipe setting below will perform any excess retraction before the wipe, else it will be performed after.",
    )
    wipe_on_loops: bool = Field(
        default=False,
        description="To minimize the visibility of the seam in a closed loop extrusion, a small inward movement is executed before the extruder leaves the loop.",
    )
    wipe_speed: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="80%",
        description="The wipe speed is determined by the speed setting specified in this configuration. If the value is expressed as a percentage (e.g. 80%), it will be calculated based on the travel speed setting above. The default value for this parameter is 80%.",
    )
    wipe_tower_bridging: float = Field(
        default=10.0,
        description="Maximal distance between supports on sparse infill sections.",
    )
    wipe_tower_cone_angle: Annotated[float, Field(ge=0.0, le=90.0)] = Field(
        default=30.0,
        description="Angle at the apex of the cone that is used to stabilize the wipe tower. Larger angle means wider base.",
    )
    wipe_tower_extra_flow: Annotated[float, Field(ge=100.0, le=300.0)] = Field(
        default=100.0,
        description="Extra flow used for the purging lines on the wipe tower. This makes the purging lines thicker or narrower than they normally would be. The spacing is adjusted automatically.",
    )
    wipe_tower_extra_rib_length: Annotated[float, Field(le=300.0)] = Field(
        default=0.0,
        description="Positive values can increase the size of the rib wall, while negative values can reduce the size. However, the size of the rib wall can not be smaller than that determined by the cleaning volume.",
    )
    wipe_tower_extra_spacing: Annotated[float, Field(ge=100.0, le=300.0)] = (
        Field(
            default=100.0,
            description="Spacing of purge lines on the wipe tower.",
        )
    )
    wipe_tower_filament: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=0,
        description="The extruder to use when printing perimeter of the wipe tower. Set to 0 to use the one that is available (non-soluble would be preferred).",
    )
    wipe_tower_fillet_wall: bool = Field(
        default=True, description="The wall of prime tower will fillet."
    )
    wipe_tower_max_purge_speed: Annotated[float, Field(ge=10.0)] = Field(
        default=90.0,
        description="The maximum print speed when purging in the wipe tower and printing the wipe tower sparse layers. When purging, if the sparse infill speed or calculated speed from the filament max volumetric speed is lower, the lowest will be used instead.\n\nWhen printing the sparse layers, if the internal perimeter speed or calculated speed from the filament max volumetric speed is lower, the lowest will be used instead.\n\nIncreasing this speed may affect the tower's stability as well as increase the force with which the nozzle collides with any blobs that may have formed on the wipe tower.\n\nBefore increasing this parameter beyond the default of 90 mm/s, make sure your printer can reliably bridge at the increased speeds and that ooze when tool changing is well controlled.\n\nFor the wipe tower external perimeters the internal perimeter speed is used regardless of this setting.",
    )
    wipe_tower_no_sparse_layers: bool = Field(
        default=False,
        description="If enabled, the wipe tower will not be printed on layers with no tool changes. On layers with a tool change, extruder will travel downward to print the wipe tower. User is responsible for ensuring there is no collision with the print.",
    )
    wipe_tower_rib_width: Annotated[float, Field(ge=0.0, le=300.0)] = Field(
        default=8.0,
        description="Rib width is always less than half the prime tower side length.",
    )
    wipe_tower_rotation_angle: float = Field(
        default=0.0,
        description="Wipe tower rotation angle with respect to X axis.",
    )
    wipe_tower_type: Literal["type1", "type2"] = Field(
        default="type2",
        description="Choose the wipe tower implementation for multi-material prints. Type 1 is recommended for Bambu and Qidi printers with a filament cutter. Type 2 offers better compatibility with multi-tool and MMU printers and provide overall better compatibility.",
    )
    wipe_tower_wall_type: Literal["cone", "rectangle", "rib"] = Field(
        default="rib",
        description="Wipe tower outer wall type.\n1. Rectangle: The default wall type, a rectangle with fixed width and height.\n2. Cone: A cone with a fillet at the bottom to help stabilize the wipe tower.\n3. Rib: Adds four ribs to the tower wall for enhanced stability.",
    )
    wipe_tower_x: list[float] = Field(default=[15.0])
    wipe_tower_y: list[float] = Field(default=[220.0])
    wiping_volumes_extruders: list[float] = Field(
        default=[70.0, 70.0, 70.0, 70.0, 70.0, 70.0, 70.0, 70.0, 70.0, 70.0],
        description="This vector saves required volumes to change from/to each tool used on the wipe tower. These values are used to simplify creation of the full purging volumes below.",
    )
    wrapping_detection_gcode: str = ""
    wrapping_detection_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(default=20, description="Clumping detection layers.")
    wrapping_exclude_area: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(default=[], description="Probing exclude area of clumping.")
    xy_contour_compensation: float = Field(
        default=0.0,
        description="Contours of objects will expand or contract in the XY plane by the configured value. Positive values make contours bigger, negative values make contours smaller. This function is used to adjust sizes slightly when the objects have assembling issues.",
    )
    xy_hole_compensation: float = Field(
        default=0.0,
        description="Holes in objects will expand or contract in the XY plane by the configured value. Positive values make holes bigger, negative values make holes smaller. This function is used to adjust sizes slightly when the objects have assembling issues.",
    )
    z_hop: list[Annotated[float, Field(ge=0.0, le=5.0)]] = Field(
        default=[0.4],
        description="Whenever the retraction is done, the nozzle is lifted a little to create clearance between nozzle and the print. It prevents nozzle from hitting the print when travel move. Using spiral lines to lift Z can prevent stringing.",
    )
    z_hop_types: list[
        Literal["Auto Lift", "Normal Lift", "Slope Lift", "Spiral Lift"]
    ] = Field(default=["Slope Lift"], description="Type of Z-hop.")
    z_offset: float = Field(
        default=0.0,
        description="This value will be added (or subtracted) from all the Z coordinates in the output G-code. It is used to compensate for bad Z endstop position: for example, if your endstop zero actually leaves the nozzle 0.3mm far from the print bed, set this to -0.3 (or fix your endstop).",
    )
    zaa_dont_alternate_fill_direction: bool = Field(
        default=False,
        description="Disable alternating fill direction when using Z contouring.",
    )
    zaa_enabled: bool = Field(
        default=False,
        description="Enable Z-layer contouring (aka Z-layer anti-aliasing).",
    )
    zaa_min_z: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.05,
        description="Minimum Z-layer height.\nAlso controls the slicing plane.",
    )
    zaa_minimize_perimeter_height: Annotated[float, Field(ge=0.0, le=90.0)] = (
        Field(
            default=35.0,
            description="Reduce the height of top-surface perimeters to match the model edge height.\nAffects perimeters with a slope less than this angle (degrees).\nA reasonable value is 35. Set to 0 to disable.",
        )
    )

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data: Any) -> Any:
        return data


__all__ = ["PrintOptions"]

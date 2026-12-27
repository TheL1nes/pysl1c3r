# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, ClassVar, Literal

from pydantic import ConfigDict, Field, model_validator

from pysl1c3r.core import BaseOrcaSlicerOptions


class PrintOptions(BaseOrcaSlicerOptions):
    model_config: ClassVar[ConfigDict] = ConfigDict(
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
        description="Klipper's max_accel_to_decel will be adjusted to this % of acceleration.",
    )
    activate_air_filtration: list[bool] = Field(
        default=[False],
        description="Activate for better air filtration.\nG-code command: M106 P3 S(0-255)",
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
        description='Enable this option for automated chamber temperature control. This option activates the emitting of an M191 command before the "machine_start_gcode" which sets the chamber temperature and waits until it is reached. In addition, it emits an M141 command at the end of the print to turn off the chamber heater, if present.\n\nThis option relies on the firmware supporting the M191 and M141 commands either via macros or natively and is usually used when an active chamber heater is installed.',
    )
    adaptive_bed_mesh_margin: float = Field(
        default=0.0,
        description="This option determines the additional distance by which the adaptive bed mesh area should be expanded in the XY directions.",
    )
    adaptive_infill_gradient: Literal["exponential", "linear", "quadratic"] = (
        Field(
            default="linear",
            description="How the density changes from the surface to the center of the object.\nLinear: the density changes at a constant rate.\nQuadratic: the density stays close to the sparse infill density near the surface and changes faster towards the center.\nExponential: the density changes quickly just below the surface and levels off towards the center.",
        )
    )
    adaptive_infill_interior_density: Annotated[
        float, Field(ge=1.0, le=100.0)
    ] = Field(
        default=5.0,
        description="Density of the adaptive infill at the center of the object.",
    )
    adaptive_infill_mode: Literal[
        "disabled",
        "distance_warp",
        "lobes",
        "normal_x",
        "normal_y",
        "normal_z",
        "smooth_blend",
        "stepped_shells",
    ] = Field(
        default="disabled",
        description="Grades the Gyroid and TPMS infill inside the object: its cells grow from the surface of the object towards its center. The sparse infill density is used at the surface and the interior density at the center.\nDistance warp, Smooth blend and Stepped shells follow the distance to the nearest surface, including the top and bottom, with the interior density at the point farthest from it:\n - Distance warp: one continuous pattern, stretched and sheared where the distance changes across directions, as in plates and long parts.\n - Smooth blend: the patterns of neighbouring densities blended into each other, with small loops where they meet.\n - Stepped shells: shells of the regular pattern at densities about 1.5 times apart, their lines joined along the shell boundaries.\n - Lobes: follows the 3D shape of the object, including its top and bottom. Every lobe, a part joined to the rest by a narrower neck, is graded towards its own center.\n - Normal Z, Y or X: follows the sections of the object normal to that axis, so the density does not change along it.",
    )
    adaptive_pressure_advance: list[bool] = Field(
        default=[False],
        description="With increasing print speeds (and hence increasing volumetric flow through the nozzle) and increasing accelerations, it has been observed that the effective PA value typically decreases. This means that a single PA value is not always 100% optimal for all features and a compromise value is usually used that does not cause too much bulging on features with lower flow speed and accelerations while also not causing gaps on faster features.\n\nThis feature aims to address this limitation by modeling the response of your printer's extrusion system depending on the volumetric flow speed and acceleration it is printing at. Internally, it generates a fitted model that can extrapolate the needed pressure advance for any given volumetric flow speed and acceleration, which is then emitted to the printer depending on the current print conditions.\n\nWhen enabled, the pressure advance value above is overridden. However, a reasonable default value above is strongly recommended to act as a fallback and for when tool changing.\n\n",
    )
    adaptive_pressure_advance_bridges: list[Annotated[float, Field(le=2.0)]] = (
        Field(
            default=[0.0],
            description="Static pressure advance value for bridges. Set to 0 to apply the same pressure advance as equivalent walls (using adaptive settings if enabled).\n\nA lower PA value when printing bridges helps reduce the appearance of slight under-extrusion immediately after bridges. This is caused by the pressure drop in the nozzle when printing in the air and a lower PA helps counteract this.",
        )
    )
    adaptive_pressure_advance_model: list[str] = Field(
        default=["0,0,0\n0,0,0"],
        description="Add sets of pressure advance (PA) values, the volumetric flow speeds and accelerations they were measured at, separated by a comma. One set of values per line. For example\n0.04,3.96,3000\n0.033,3.96,10000\n0.029,7.91,3000\n0.026,7.91,10000\n\nHow to calibrate:\n1. Run the pressure advance test for at least 3 speeds per acceleration value. It is recommended that the test is run for at least the speed of the external perimeters, the speed of the internal perimeters and the fastest feature print speed in your profile (usually its the sparse or solid infill). Then run them for the same speeds for the slowest and fastest print accelerations, and no faster than the recommended maximum acceleration as given by the Klipper input shaper\n2. Take note of the optimal PA value for each volumetric flow speed and acceleration. You can find the flow number by selecting flow from the color scheme drop down and move the horizontal slider over the PA pattern lines. The number should be visible at the bottom of the page. The ideal PA value should be decreasing the higher the volumetric flow is. If it is not, confirm that your extruder is functioning correctly. The slower and with less acceleration you print, the larger the range of acceptable PA values. If no difference is visible, use the PA value from the faster test\n3. Enter the triplets of PA values, Flow and Accelerations in the text box here and save your filament profile.",
    )
    adaptive_pressure_advance_overhangs: list[bool] = Field(
        default=[False],
        description="Enable adaptive PA whenever there are flow changes in a feature, such as line width changes in a corner or overhangs.\n\nNot compatible with Prusa printers as they pause to process PA changes, which causes delays and defects.\n\nThis is an experimental option, as if the PA profile is not set accurately, it will cause uniformity issues.",
    )
    additional_cooling_fan_speed: list[
        Annotated[int, Field(ge=0.0, le=100.0)]
    ] = Field(
        default=[0],
        description="Speed of auxiliary part cooling fan. Auxiliary fan will run at this speed during printing except the first several layers which is defined by no cooling layers.\nPlease enable auxiliary_fan in printer settings to use this feature.\nG-code command: M106 P2 S(0-255)",
    )
    additional_fan_full_speed_layer: list[
        Annotated[int, Field(ge=0.0, le=1000.0)]
    ] = Field(
        default=[0],
        description='Auxiliary fan speed will be ramped up linearly from layer "For the first" to maximum at layer "Full fan speed at layer".\n"Full fan speed at layer" will be ignored if lower than "For the first", in which case the fan will run at maximum allowed speed at layer "For the first" + 1.',
    )
    align_infill_direction_to_model: bool = Field(
        default=False,
        description="Aligns infill, bridge, ironing, and top/bottom surface directions to follow the model's orientation on the build plate.\nWhen enabled, these directions rotate together with the model so the printed features keep their intended orientation relative to the part, preserving optimal strength and surface characteristics regardless of how the model is placed.",
    )
    alternate_extra_wall: bool = Field(
        default=False,
        description="This setting adds an extra wall to every other layer. This way the infill gets wedged vertically between the walls, resulting in stronger prints.\n\nWhen this option is enabled, the ensure vertical shell thickness option needs to be disabled.\n\nUsing lightning infill together with this option is not recommended as there is limited infill to anchor the extra perimeters to.",
    )
    area_fill: Annotated[float, Field(ge=0.0)] = 50.0
    auxiliary_fan: bool = Field(
        default=False,
        description="Enable this option if machine has auxiliary part cooling fan.\nG-code command: M106 P2 S(0-255).",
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
        description='Unprintable area in XY plane. For example, X1 Series printers use the front left corner to cut filament during filament change. The area is expressed as a polygon in the format "XxY, XxY, ...". It constrains material and model placement, but allows machine travel. Configure toolhead collision volumes separately for G-code checking and travel avoidance.',
    )
    bed_exclude_volume_mode: Literal[
        "per_extruder", "shared", "toolhead_offset"
    ] = Field(
        default="shared",
        description="Choose whether all nozzles use the same collision volumes, derive toolhead-relative volumes from each nozzle's XY offset, or configure independent volumes for every extruder. In individual mode, select each extruder on the Extruder page to configure its volumes.",
    )
    bed_exclude_volumes: str = Field(
        default="",
        description='Collision volumes used for model and generated-material exclusion, G-code checking, and travel avoidance. Use "XxY, XxY, ..." for a full-height polygon or "ZMIN..ZMAX;XxY, XxY, ..." for a Z-limited volume. Separate multiple volumes with "|". These volumes are additional to the excluded bed area. Automatic arrangement conservatively uses the bounding box of a non-convex volume.',
    )
    bed_mesh_max: Annotated[tuple[float, float], Field(strict=False)] = Field(
        default=(99999.0, 99999.0),
        description="This option sets the max point for the allowed bed mesh area. Due to the probe's XY offset, most printers are unable to probe the entire bed. To ensure the probe point does not go outside the bed area, the minimum and maximum points of the bed mesh should be set appropriately. OrcaSlicer ensures that adaptive_bed_mesh_min/adaptive_bed_mesh_max values do not exceed these min/max points. This information can usually be obtained from your printer manufacturer.\n\nThe default setting is (99999, 99999), which means there are no limits, thus allowing probing across the entire bed.",
    )
    bed_mesh_min: Annotated[tuple[float, float], Field(strict=False)] = Field(
        default=(-99999.0, -99999.0),
        description="This option sets the min point for the allowed bed mesh area. Due to the probe's XY offset, most printers are unable to probe the entire bed. To ensure the probe point does not go outside the bed area, the minimum and maximum points of the bed mesh should be set appropriately. OrcaSlicer ensures that adaptive_bed_mesh_min/adaptive_bed_mesh_max values do not exceed these min/max points. This information can usually be obtained from your printer manufacturer.\n\nThe default setting is (-99999, -99999), which means there are no limits, thus allowing probing across the entire bed.",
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
    belt_frame_tilt_angle: Annotated[
        float, Field(ge=-89.9000015258789, le=89.9000015258789)
    ] = Field(
        default=45.0,
        description="Tilt angle (degrees) used to derive the machine-frame shear (cot) and scale (1/|sin|) applied to G-code. Only used when 'Decouple machine-frame tilt' is enabled; otherwise the belt tilt angle is used.",
    )
    belt_frame_tilt_decouple: bool = Field(
        default=False,
        description="Expert override: set the machine-frame (G-code shear/scale) tilt angle independently of the pre-slice rotation angle. When disabled, the machine-frame transform is derived from the belt tilt angle, so a single angle drives both stages. Enable only to compensate for a machine whose physical gantry tilt differs from the slicing rotation.",
    )
    belt_printer: bool = Field(
        default=False,
        description="Enable belt printer mode. Belt printers use a conveyor belt as the build surface, tilted at an angle (typically 45 degrees). The slicer will rotate the slicing plane and transform G-code coordinates for the tilted build surface.",
    )
    belt_printer_infinite_y: bool = Field(
        default=True,
        description="Enable infinite Y axis for belt printers. When enabled, the Y axis build volume limit is effectively removed, allowing objects of any length to be printed along the belt direction.",
    )
    belt_purge_tower_object: bool = Field(
        default=False,
        description="Marks the auto-generated belt purge prism. Managed automatically; do not set manually.",
    )
    belt_purge_tower_width: Annotated[float, Field(ge=1.0)] = Field(
        default=35.0,
        description="Width (machine X, across the belt) of the purge prism that is automatically generated on belt printers when the belt purge tower is enabled and multiple filaments are used. Filament-change purging is routed into this prism's extrusions instead of a classic wipe tower. Its height is computed automatically from the worst-case purge volume per layer: a wider prism results in a shorter one.",
    )
    belt_slice_rotation: Literal["none", "x", "y", "z"] = Field(
        default="x",
        description="Axis the mesh is rotated about before slicing. This is the belt printer's tilt: an isometric (no distortion) rotation that also drives bed rendering and support gravity tilt, and that the G-code back-transform inverts before the machine-frame shear/scale and remap. X is the typical gantry tilt (belt travels along Y).",
    )
    belt_slice_rotation_angle: Annotated[float, Field(ge=-180.0, le=180.0)] = (
        Field(
            default=45.0,
            description="Tilt angle of the belt surface, in degrees. Most belt printers use 45°. Positive values rotate counter-clockwise looking down the positive tilt axis; the magnitude is also the physical belt tilt used for bed rendering and support gravity.",
        )
    )
    belt_support_floor_offset: Annotated[float, Field(ge=-500.0, le=500.0)] = (
        Field(
            default=0.0,
            description="Shifts the computed belt floor up or down (mm). Negative values lower the floor, allowing more supports to survive. Use this to diagnose belt floor formula issues.",
        )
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
    bottom_color_penetration_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description="The number of layers, including the bottom surface layer, that take the color painted on a bottom surface. Set to 0 to use the bottom shell layers. A value larger than the bottom shell also colors the sparse infill above the painted area.",
    )
    bottom_layer_direction: Annotated[float, Field(ge=-1.0, le=360.0)] = Field(
        default=-1.0,
        description="Fixed angle for the bottom solid infill lines.\nSet to -1 to follow the default solid infill direction.",
    )
    bottom_shell_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=3,
        description="This is the number of solid layers of bottom shell, including the bottom surface layer. When the thickness calculated by this value is thinner than bottom shell thickness, the bottom shell layers will be increased.",
    )
    bottom_shell_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="The number of bottom solid layers is increased when slicing if the thickness calculated by bottom shell layers is thinner than this value. This can avoid having too thin a shell when layer height is small. 0 means that this setting is disabled and the thickness of the bottom shell is determined simply by the number of bottom shell layers.",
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
    bottom_surface_fill_order: Literal["default", "inward", "outward"] = Field(
        default="default",
        description="Direction in which bottom surfaces are filled when using a center-based pattern (Concentric, Spiral Inset, Archimedean Chords, Octagram Spiral).\nInward starts each surface with the wider outer curves, which improves first layer adhesion on build plates where the tight curves at the center may not stick. Outward starts at the center, pushing any excess material towards the edge.\nDefault uses shortest-path ordering, which may run in either direction.",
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
        "spiralinset",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonic",
        description="This is the line pattern of bottom surface infill, not including bridge infill.",
    )
    bridge_acceleration: list[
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
        default=["50%"],
        description="Acceleration of bridges. If the value is expressed as a percentage (e.g. 50%), it will be calculated based on the outer wall acceleration.",
    )
    bridge_angle: Annotated[float, Field(ge=0.0, le=180.0)] = Field(
        default=0.0,
        description="External Bridging angle override.\nIf left to zero, the bridging angle will be calculated automatically for each specific bridge.\nOtherwise the provided angle will be used according to:\n - The absolute coordinates\n - The absolute coordinates + Model rotation: If Align directions to model is enabled\n - The optimal automatic angle + this value: If 'Relative Bridge Angle' is enabled\n\nUse 180° for zero absolute angle.",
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
        description="Line width of the Bridge. If expressed as a %, it will be computed over the nozzle diameter.\nRecommended to use with a higher Bridge density or Bridge flow ratio.\n\nThe maximum value is 100% or the nozzle diameter.\nIf set to 0, the line width will match the Internal solid infill width, or the nozzle diameter for thick bridges.",
    )
    bridge_no_support: bool = Field(
        default=False,
        description="This disables supporting bridges, which decreases the amount of support required. Bridges can usually be printed directly without support over a reasonable distance.",
    )
    bridge_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[25.0],
        description="Speed of the externally visible bridge extrusions.\n\nIn addition, if Slow down for curled perimeters is disabled, it will be the print speed of overhang walls that are supported by less than 13%, whether they are part of a bridge or an overhang.",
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
    brim_ears_outer_only: bool = Field(
        default=False,
        description="Generate mouse ears only on the outer contour of the model, excluding holes and enclosed sections.",
    )
    brim_flow_ratio: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=1.0,
        description="This factor affects the amount of material for brims.\n\nThe actual brim flow used is calculated by multiplying this value by the filament flow ratio, and if set, the object's flow ratio.\n\nNote: The resulting value will not be affected by the first-layer flow ratio.",
    )
    brim_object_gap: Annotated[float, Field(ge=0.0, le=2.0)] = Field(
        default=0.0,
        description="This creates a gap between the innermost brim line and the object and can make the brim easier to remove.",
    )
    brim_type: Literal[
        "auto_brim",
        "brim_ears",
        "inner_only",
        "leading_edge_only",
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
        description="This is the distance from the model to the outermost brim line.",
    )
    build_plate_tilt_x: Annotated[float, Field(ge=-89.0, le=89.0)] = Field(
        default=0.0,
        description="Tilt angle of the build plate along the X axis. A positive value tilts the plate so the +X side is higher, shifting gravity toward -X and increasing overhangs on the +X side. A negative value tilts the -X side higher. Set to 0 for no X-axis tilt. In belt printer mode, this is automatically synced to the belt angle.",
    )
    build_plate_tilt_y: Annotated[float, Field(ge=-89.0, le=89.0)] = Field(
        default=0.0,
        description="Tilt angle of the build plate along the Y axis. A positive value tilts the plate so the +Y side is higher, shifting gravity toward -Y and increasing overhangs on the +Y side. A negative value tilts the -Y side higher. Set to 0 for no Y-axis tilt.",
    )
    calib_flowrate_topinfill_special_order: bool = False
    center_of_surface_pattern: Literal[
        "each_assembly", "each_model", "each_surface"
    ] = Field(
        default="each_surface",
        description="Chooses where the centering point of centered top/bottom surface patterns (Archimedean Chords, Octagram Spiral) is placed.\n - Each Surface: centers the pattern on every individual surface region, so each island is symmetric on its own.\n - Each Model: centers the pattern on each connected body. Parts that touch or overlap share one center; parts detached from the rest each get their own.\n - Each Assembly: uses a single shared center for the whole object or assembly.",
    )
    chamber_minimal_temperature: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(
        default=[0],
        description='This is the chamber temperature at which printing should start, while the chamber continues heating toward the "Target" chamber temperature. For example, set the Target to 60 and the Minimal to 50 to begin printing once the chamber reaches 50℃, without waiting for the full 60℃.\n\nIt sets a G-code variable named chamber_minimal_temperature, which can be passed to your print start macro or a heat soak macro, like this:\nPRINT_START (other variables) CHAMBER_MIN_TEMP=[chamber_minimal_temperature]\n\nUnlike the "Target" chamber temperature, this option does not emit any M141/M191 commands; it only exposes the value to your custom G-code. It should not exceed the "Target" chamber temperature.',
    )
    chamber_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[0],
        description="For high-temperature materials like ABS, ASA, PC, and PA, a higher chamber temperature can help suppress or reduce warping and potentially lead to higher interlayer bonding strength. However, at the same time, a higher chamber temperature will reduce the efficiency of air filtration for ABS and ASA.\n\nFor PLA, PETG, TPU, PVA, and other low-temperature materials, this option should be disabled (set to 0) as the chamber temperature should be low to avoid extruder clogging caused by material softening at the heat break.\n\nIf enabled, this parameter also sets a G-code variable named chamber_temperature, which can be used to pass the desired chamber temperature to your print start macro, or a heat soak macro like this:\nPRINT_START (other variables) CHAMBER_TEMP=[chamber_temperature]\nThis may be useful if your printer does not support M141/M191 commands, or if you desire to handle heat soaking in the print start macro if no active chamber heater is installed.",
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
        description="A Boolean expression using the configuration values of an active printer profile. If this expression evaluates to true, this profile is considered compatible with the active printer profile.",
    )
    compatible_prints: list[str] = Field(default=[])
    compatible_prints_condition: str = Field(
        default="",
        description="A Boolean expression using the configuration values of an active print profile. If this expression evaluates to true, this profile is considered compatible with the active print profile.",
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
        description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the Cool Plate.",
    )
    cool_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[35],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the Cool Plate.",
    )
    cooling_filter_enabled: bool = Field(
        default=False,
        description="Enable this if the printer supports a cooling filter",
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
        default="Cool Plate", description="Plate types supported by the printer"
    )
    default_acceleration: list[(Annotated[float, Field(ge=0.0)]) | None] = (
        Field(
            default=[500.0],
            description="This is the default acceleration for both normal printing and travel after the first layer.",
        )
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
    default_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[0.0], description="Default jerk."
    )
    default_junction_deviation: list[
        (Annotated[float, Field(ge=0.0, le=0.30000001192092896)]) | None
    ] = Field(
        default=[0.0],
        description="Marlin Firmware Junction Deviation (replaces the traditional XY Jerk setting).",
    )
    default_nozzle_volume_type: list[
        Literal[
            "E3D High Flow",
            "Extra High Flow",
            "High Flow",
            "Hybrid",
            "Standard",
            "TPU High Flow",
        ]
    ] = Field(
        default=["Standard"],
        description="Default Nozzle volume type for extruders in this printer.",
    )
    default_print_profile: str = Field(
        default="",
        description="Default process profile when switching to this machine profile.",
    )
    default_sla_material_profile: str = ""
    default_sla_print_profile: str = ""
    deretract_speed_extruder_change: list[(float) | None] = Field(
        default=[0.0],
        description="Speed for reloading filament into the nozzle when switching extruder.",
    )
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
        description="This detects the overhang percentage relative to line width and uses a different speed to print. For 100% overhang, bridging speed is used.",
    )
    detect_thin_wall: bool = Field(
        default=False,
        description="This detects thin walls which can’t contain two lines and uses a single line to print. It may not print as well because it’s not a closed loop.",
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
        description="A draft shield is useful to protect an ABS or ASA print from warping and detaching from print bed due to wind draft. It is usually needed only with open frame printers, i.e. without an enclosure.\n\nEnabled = skirt is as tall as the highest printed object. Otherwise 'Skirt height' is used.",
    )
    during_print_exhaust_fan_speed: list[
        Annotated[int, Field(ge=0.0, le=100.0)]
    ] = Field(
        default=[60],
        description="Speed of exhaust fan during printing. This speed will override the speed in filament custom G-code.",
    )
    elefant_foot_compensation: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="This shrinks the first layer on the build plate to compensate for elephant foot effect.",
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
    enable_arc_fitting: Literal["disabled", "enabled", "sparse_infill"] = Field(
        default="disabled",
        description="Fit G2 and G3 arc moves to the toolpaths. Walls and surfaces are fitted within the resolution, while sparse infill, supports and the wipe tower use fixed tolerances.\n - Disabled: only straight G1 moves are used.\n - Enabled: arcs are fitted to all toolpaths.\n - Sparse infill only: arcs are fitted to the sparse infill only, which shortens the G-code of curved infill patterns without affecting the walls and surfaces.\n\nNote: For Klipper machines, Disabled is recommended. Klipper splits arcs back into line segments, which lowers the surface quality and can increase the print time.",
    )
    enable_belt_purge_tower: bool = Field(
        default=False,
        description="Belt-printer replacement for the wipe/prime tower. When enabled on a belt printer, a purge prism is automatically generated next to the printed parts and filament-change purging is routed into it (the classic wipe tower cannot be used on belt printers because its G-code bypasses the belt transform). Only available on belt printers.",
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
    enable_mixed_color_sublayer: bool = Field(
        default=False,
        description="Enable mixed color sublayer splitting. When enabled, layers containing mixed color filaments will be split into sub-layers to achieve color mixing effects.",
    )
    enable_overhang_bridge_fan: list[bool] = Field(
        default=[True],
        description="Enable this option to allow adjustment of the part cooling fan speed for specifically for overhangs, internal and external bridges. Setting the fan speed specifically for these features can improve overall print quality and reduce warping.",
    )
    enable_overhang_speed: list[(bool) | None] = Field(
        default=[True],
        description="Enable this option to slow down when printing overhangs. The speeds for different overhang percentages are set below.",
    )
    enable_power_loss_recovery: Literal[
        "disable", "enable", "printer_configuration"
    ] = Field(
        default="printer_configuration",
        description="Choose how to control power loss recovery. When set to Printer configuration, the slicer will not emit power loss recovery G-code and will leave the printer's configuration unchanged. Applicable to Bambu Lab or Marlin 2 firmware based printers.",
    )
    enable_pre_heating: bool = False
    enable_pressure_advance: list[bool] = Field(
        default=[False],
        description="Enable pressure advance, auto calibration result will be overwritten once enabled.",
    )
    enable_prime_tower: bool = Field(
        default=False,
        description="The wiping tower can be used to clean up residue on the nozzle and stabilize the chamber pressure inside the nozzle in order to avoid appearance defects when printing objects.",
    )
    enable_support: bool = Field(
        default=False, description="This enables support generation."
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
        description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the Engineering Plate.",
    )
    eng_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=300.0)]
    ] = Field(
        default=[45],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the Engineering Plate.",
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
    exclude_object_tolerance: Annotated[float, Field(ge=0.0, le=5.0)] = Field(
        default=0.1,
        description="Maximum deviation of the object outline written to EXCLUDE_OBJECT_DEFINE from the original outline. Larger values give fewer points, which helps firmware that stalls while parsing G-code with many objects. 0 keeps every point.",
    )
    exposure_time: Annotated[float, Field(ge=0.0)] = 10.0
    extra_brim_width: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.0,
        description="Belt printers only. Widens the brim SIDEWAYS, across the belt, without extending it further ahead of or behind the object. Use it when a part needs more grip along its length than Brim width alone gives.\n\nMeasured on the belt surface, and added on top of Brim width: the brim reaches Brim-object gap + Brim width + Extra brim width to either side of the object. To extend the brim ahead of the object instead, use Leading brim length.\n\nSet to 0 to disable.",
    )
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
    extruder_bed_exclude_volumes: list[str] = Field(
        default=[""],
        description="Collision volumes used only by this extruder in individual mode. Use the same polygon and optional Z-range format as the shared collision volumes. Leave empty for no collision volumes on this extruder. Automatic arrangement conservatively uses the bounding box of a non-convex volume.",
    )
    extruder_clearance_dist_to_rod: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="Horizontal distance of the nozzle tip to the rod's farther edge. Used for collision avoidance in by-object printing.",
    )
    extruder_clearance_height_to_lid: Annotated[float, Field(ge=0.0)] = Field(
        default=120.0,
        description="Distance from the nozzle tip to the lid. Used for collision avoidance in by-object printing.",
    )
    extruder_clearance_height_to_rod: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="Distance from the nozzle tip to the lower rod. Used for collision avoidance in by-object printing.",
    )
    extruder_clearance_radius: Annotated[float, Field(ge=0.0)] = Field(
        default=40.0,
        description="Clearance radius around extruder: used for collision avoidance in by-object printing.",
    )
    extruder_colour: list[str] = Field(
        default=[""], description="Only used as a visual help on UI."
    )
    extruder_max_nozzle_count: list[
        (Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]) | None
    ] = Field(default=[1])
    extruder_nozzle_count: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1], description="extruder nozzle count")
    extruder_nozzle_stats: list[str] = Field(
        default=[],
        description="Physical nozzle counts per extruder, keyed by nozzle volume type.",
    )
    extruder_nozzle_volume_type: list[
        Literal[
            "E3D High Flow",
            "Extra High Flow",
            "High Flow",
            "Hybrid",
            "Standard",
            "TPU High Flow",
        ]
    ] = Field(
        default=["Standard"],
        description="Nozzle volume type per physical nozzle of an extruder.",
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
            description="The part cooling fan will be enabled for layers where the estimated time is shorter than this value. Fan speed is interpolated between the minimum and maximum fan speeds according to layer printing time.",
        )
    )
    fan_direction: Literal["both", "left", "right", "undefine"] = Field(
        default="undefine", description="Cooling fan direction of the printer"
    )
    fan_kickstart: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Emit a max fan speed command for this amount of seconds before reducing to target speed to kick-start the cooling fan.\nThis is useful for fans where a low PWM/power may be insufficient to get the fan started spinning from a stop, or to get the fan up to speed faster.\nSet to 0 to deactivate.",
    )
    fan_max_speed: list[Annotated[float, Field(ge=0.0, le=100.0)]] = Field(
        default=[100.0],
        description="The part cooling fan speed may be increased when auto cooling is enabled. This is the maximum speed for the part cooling fan.",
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
    farthest_point_timelapse: bool = Field(
        default=False,
        description="When enabled, the timelapse snapshot is taken at the farthest point from camera instead of traveling to the wipe tower or excess chute. Only effective in traditional timelapse mode on non-I3 printers.",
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
    filament_change_length_nc: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[10.0],
        description="When changing the hotend, it is recommended to extrude a certain length of filament from the original nozzle. This helps minimize nozzle oozing.",
    )
    filament_colour: list[str] = Field(
        default=["#F2754E"], description="Only used as a visual help on UI."
    )
    filament_colour_type: list[str] = Field(default=["1"])
    filament_cooling_before_tower: list[(float) | None] = Field(
        default=[10.0],
        description="Temperature drop before entering the wipe tower.",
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
        default=[0.0],
        description="Filament price, for statistical purposes only.",
    )
    filament_density: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[0.0],
        description="Filament density, for statistical purposes only.",
    )
    filament_deretraction_speed: list[(float) | None] = Field(
        default=[0.0],
        description="Speed for reloading filament into the nozzle. Zero means same speed of retraction.",
    )
    filament_dev_ams_drying_ams_limitations: list[str] = Field(default=[""])
    filament_dev_ams_drying_heat_distortion_temperature: list[float] = Field(
        default=[0.0]
    )
    filament_dev_ams_drying_temperature: list[float] = Field(default=[0.0])
    filament_dev_ams_drying_time: list[float] = Field(default=[0.0])
    filament_dev_chamber_drying_bed_temperature: list[float] = Field(
        default=[0.0]
    )
    filament_dev_chamber_drying_time: list[float] = Field(default=[0.0])
    filament_dev_drying_cooling_temperature: list[float] = Field(default=[0.0])
    filament_dev_drying_softening_temperature: list[float] = Field(
        default=[0.0]
    )
    filament_dev_value_count: list[str] = Field(
        default=[], description="Filament device value count"
    )
    filament_diameter: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.75],
        description="Filament diameter is used to calculate extrusion variables in G-code, so it is important that this is accurate and precise.",
    )
    filament_end_gcode: list[str] = Field(
        default=[" "],
        description="Add end G-code when finishing the printing of this filament.",
    )
    filament_extruder_compatibility: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(
        default=[0],
        description="A single 32-bit int encoding the compatibility level of a filament across all extruders (up to 10). Every 3 bits represent one extruder (bits [3*i, 3*i+2] for extruder i). 0: printable, 1: error, 2: critical warning, 3: warning, 4-7: reserved.",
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
    filament_flush_temp_fast: list[
        (Annotated[int, Field(ge=0.0, le=1500.0)]) | None
    ] = Field(
        default=[0], description="Flush temperature used in fast purge mode."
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
    filament_is_mixed: list[bool] = Field(
        default=[False],
        description="Whether this filament slot is a mixed filament composed of multiple physical filaments",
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
    filament_map_2: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(
        default=[1],
        description="Filament map to the index identified by extruder and nozzle_volume_type",
    )
    filament_map_mode: Literal[
        "Auto For Flush", "Auto For Match", "Manual", "Nozzle Manual"
    ] = Field(
        default="Auto For Flush",
        description="Filament mapping mode used as plate param.",
    )
    filament_max_temperature_drop_when_ec: list[float] = Field(default=[0.0])
    filament_max_volumetric_speed: list[Annotated[float, Field(ge=0.0)]] = (
        Field(
            default=[2.0],
            description="This setting is the volume of filament that can be melted and extruded per second. Printing speed is limited by max volumetric speed, in case of too high and unreasonable speed setting. This value cannot be zero.",
        )
    )
    filament_minimal_purge_on_wipe_tower: list[
        Annotated[float, Field(ge=0.0)]
    ] = Field(
        default=[15.0],
        description="After a tool change, the exact position of the newly loaded filament inside the nozzle may not be known, and the filament pressure is likely not yet stable. Before purging the print head into an infill or a sacrificial object, Orca Slicer will always prime this amount of material into the wipe tower to produce successive infill or sacrificial object extrusions reliably.",
    )
    filament_mixed_components: list[str] = Field(
        default=[""],
        description='Comma-separated 1-based indices of component filaments, e.g. "1,3"',
    )
    filament_mixed_gradient: list[bool] = Field(
        default=[False],
        description="Enable Z-direction gradient mode for mixed filament sub-layers. When enabled, the sub-layer ratios vary linearly across layers.",
    )
    filament_mixed_gradient_curve: list[str] = Field(
        default=[""],
        description='Optional Photoshop-style custom curve mapping Z progress to the first component ratio. Encoded as pipe-separated control points, either "x,y" (legacy) or "x,y,m_in,m_out" when a tangent override is needed (empty token or "nan" means use PCHIP default). x in [0,1]; y is clamped to the configured ratio range, e.g. "0,0.15|0.5,0.50|1,0.85". When empty, the linear gradient_range is used instead.',
    )
    filament_mixed_gradient_per_part: list[bool] = Field(
        default=[False],
        description="When gradient mode is enabled, apply the gradient to each part of an assembly independently rather than treating the whole assembly as one Z range.",
    )
    filament_mixed_gradient_range: list[str] = Field(
        default=[""],
        description='Start and end ratios for the first component in gradient mode. Comma-separated pair, e.g. "0.10,0.90" means 10% to 90%.',
    )
    filament_mixed_sublayer_ratios: list[str] = Field(
        default=[""],
        description='Comma-separated ratio values summing to 1.0, e.g. "0.7,0.3"',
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
    filament_nozzle_map: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[1])
    filament_plugin_config_overrides: str = Field(
        default="",
        description="Configuration for the plugin capabilities this preset uses, overriding the global Capabilities configuration. Stored as a raw JSON array and edited through the dialog behind the button, never typed in directly.",
    )
    filament_pre_cooling_temperature: list[
        (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None
    ] = Field(
        default=[0],
        description="To prevent oozing, the nozzle temperature will be cooled during ramming. Therefore, the ramming time must be greater than the cooldown time. 0 means disabled.",
    )
    filament_pre_cooling_temperature_nc: list[
        (Annotated[int, Field(ge=0.0, le=2147483647.0)]) | None
    ] = Field(
        default=[0],
        description="To prevent oozing, the nozzle temperature will be cooled during ramming. 0 means disabled.\n\nNote: only a cooldown command and fan activation are triggered, reaching the target temperature is not guaranteed.",
    )
    filament_preheat_temperature_delta: list[(float) | None] = Field(
        default=[0.0],
        description="Temperature delta applied during pre-heating before tool change.",
    )
    filament_prime_volume: list[Annotated[float, Field(ge=1.0)]] = Field(
        default=[45.0],
        description="The volume of material required to prime the extruder on the tower, excluding a hotend change.",
    )
    filament_prime_volume_nc: list[Annotated[float, Field(ge=1.0)]] = Field(
        default=[60.0],
        description="The volume of material required to prime the extruder for a hotend change on the tower.",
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
    filament_ramming_travel_time: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="To prevent oozing, the nozzle will perform a reverse travel movement for a certain period after the ramming is complete. The setting define the travel time.",
    )
    filament_ramming_travel_time_nc: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="To prevent oozing, the nozzle will perform a reverse travel movement for a certain period after the ramming is complete. The setting define the travel time.",
    )
    filament_ramming_volumetric_speed: list[
        (Annotated[float, Field(ge=-1.0, le=200.0)]) | None
    ] = Field(
        default=[-1.0],
        description="The maximum volumetric speed for ramming before extruder change, where -1 means using the maximum volumetric speed.",
    )
    filament_ramming_volumetric_speed_nc: list[
        (Annotated[float, Field(ge=-1.0, le=200.0)]) | None
    ] = Field(
        default=[-1.0],
        description="The maximum volumetric speed for ramming before a hotend change, where -1 means using the maximum volumetric speed.",
    )
    filament_retract_after_wipe: list[(float) | None] = Field(
        default=[0.0],
        description="This is the length of fast retraction after wipe, relative to retraction length.\nThe value will be clamped by 100% minus the retract amount before the wipe value.",
    )
    filament_retract_before_wipe: list[(float) | None] = Field(
        default=[100.0],
        description="This is the length of fast retraction before a wipe, relative to retraction length.",
    )
    filament_retract_length_nc: list[
        (Annotated[float, Field(ge=0.0, le=18.0)]) | None
    ] = Field(
        default=[10.0],
        description="When this retraction value is modified, it will be used as the amount of filament retracted inside the hotend before changing hotends.",
    )
    filament_retract_length_toolchange: list[(float) | None] = Field(
        default=[10.0],
        description="When retraction is triggered before changing tool, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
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
    filament_retract_restart_extra_toolchange: list[(float) | None] = Field(
        default=[0.0],
        description="When the retraction is compensated after changing tool, the extruder will push this additional amount of filament.",
    )
    filament_retract_when_changing_layer: list[(bool) | None] = Field(
        default=[False],
        description="This forces a retraction on layer changes.",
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
        description="Enter the shrinkage percentage that the filament will get after cooling (94% if you measure 94mm instead of 100mm). The part will be scaled in XY to compensate. For multi-material prints, ensure filament shrinkage matches across all used filaments.\nBe sure to allow enough space between objects, as this compensation is done after the checks.",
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
        description="G-code added when the printer starts using this filament",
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
        default=["PLA"], description="Filament material type"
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
    filament_volume_map: list[
        Annotated[int, Field(ge=-2147483648.0, le=2147483647.0)]
    ] = Field(default=[0])
    filament_wipe: list[(bool) | None] = Field(
        default=[False],
        description="This moves the nozzle along the last extrusion path when retracting to clean any leaked material on the nozzle. This can minimize blobs when printing a new part after traveling.",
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
            description="Whenever there is a retraction, the nozzle is lifted a little to create clearance between the nozzle and the print. This prevents the nozzle from hitting the print when traveling more. Using spiral lines to lift Z can prevent stringing.",
        )
    )
    filament_z_hop_types: list[
        (Literal["Auto Lift", "Normal Lift", "Slope Lift", "Spiral Lift"])
        | None
    ] = Field(default=["Slope Lift"], description="Type of Z-hop.")
    file_start_gcode: str = Field(
        default="",
        description="G-code written at the very top of the output file, before any other content. Useful for adding metadata that printer firmware reads from the first lines of the file (e.g. estimated print time, filament usage). Supports placeholders like {print_time_total_sec}, {print_time_day}, {print_time_hour}, {print_time_minute}, {print_time_sec} and {used_filament_length}.",
    )
    filename_format: str = Field(
        default="{input_filename_base}_{filament_type[initial_tool]}_{print_time}.gcode",
        description="Users can decide project file names when exporting.",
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
        description="Purging after filament change will be done inside objects' infills. This may lower the amount of waste and decrease the print time. If the walls are printed with transparent filament, the mixed color infill will be visible. It will not take effect unless the prime tower is enabled.",
    )
    flush_into_objects: bool = Field(
        default=False,
        description="This object will be used to purge the nozzle after a filament change to save filament and decrease the print time. Colors of the objects will be mixed as a result. It will not take effect unless the prime tower is enabled.",
    )
    flush_into_support: bool = Field(
        default=True,
        description="Purging after filament change will be done inside objects' support. This may lower the amount of waste and decrease the print time. It will not take effect unless a prime tower is enabled.",
    )
    flush_multiplier: list[float] = Field(
        default=[0.3],
        description="The actual flushing volumes is equal to the flush multiplier value multiplied by the flushing volumes in the table.",
    )
    flush_multiplier_fast: list[float] = Field(
        default=[1.2],
        description="The flush multiplier used in fast purge mode.",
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
        description="This setting makes the toolhead randomly jitter while printing walls so that the surface has a rough textured look. This setting controls the fuzzy position.",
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
        description="Fuzzy skin generation mode. Works only with Arachne!\nDisplacement: Сlassic mode when the pattern is formed by shifting the nozzle sideways from the original path.\nExtrusion: The mode when the pattern formed by the amount of extruded plastic. This is the fast and straight algorithm without unnecessary nozzle shake that gives a smooth pattern. But it is more useful for forming loose walls in the entire they array.\nCombined: Joint mode [Displacement] + [Extrusion]. The appearance of the walls is similar to [Displacement] Mode, but it leaves no pores between the perimeters.\n\nAttention! The [Extrusion] and [Combined] modes works only the fuzzy_skin_thickness parameter not more than the thickness of printed loop. At the same time, the width of the extrusion for a particular layer should also not be below a certain level. It is usually equal 15-25% of a layer height. Therefore, the maximum fuzzy skin thickness with a perimeter width of 0.4 mm and a layer height of 0.2 mm will be 0.4-(0.2*0.25)=±0.35mm! If you enter a higher parameter than this, the error Flow::spacing() will displayed, and the model will not be sliced. You can choose this number until this error is repeated.",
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
        description="The width of jittering: it’s recommended to keep this lower than the outer wall line width.",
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
    gap_infill_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[30.0],
        description="This is the speed for gap infill. Gaps usually have irregular line width and should be printed more slowly.",
    )
    gcode_add_line_number: bool = Field(
        default=False,
        description="Enable this to add line number(Nx) at the beginning of each G-code line.",
    )
    gcode_comments: bool = Field(
        default=False,
        description="Enable this to get a commented G-code file, with each line explained by a descriptive text.\n\nIf you print from SD card, the additional weight of the file could make your firmware slow down.",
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
        description="Enable this to add comments into the G-code labeling print moves with what object they belong to, which is useful for the Octoprint CancelObject plug-in.\n\nThis setting is NOT compatible with Single Extruder Multi Material setup and Wipe into Object / Wipe into Infill.",
    )
    gcode_remap_x: Literal[
        "neg_x",
        "neg_y",
        "neg_z",
        "pos_x",
        "pos_y",
        "pos_z",
        "rev_x",
        "rev_y",
        "rev_z",
    ] = Field(
        default="pos_x",
        description="Which slicing axis maps to machine X in G-code output. Applied AFTER slicing, during G-code generation.",
    )
    gcode_remap_y: Literal[
        "neg_x",
        "neg_y",
        "neg_z",
        "pos_x",
        "pos_y",
        "pos_z",
        "rev_x",
        "rev_y",
        "rev_z",
    ] = Field(
        default="pos_y",
        description="Which slicing axis maps to machine Y in G-code output. Applied AFTER slicing, during G-code generation.",
    )
    gcode_remap_z: Literal[
        "neg_x",
        "neg_y",
        "neg_z",
        "pos_x",
        "pos_y",
        "pos_z",
        "rev_x",
        "rev_y",
        "rev_z",
    ] = Field(
        default="pos_z",
        description="Which slicing axis maps to machine Z in G-code output. Applied AFTER slicing, during G-code generation.",
    )
    gcode_skip_config_block: bool = Field(
        default=False,
        description="Do not write the CONFIG_BLOCK (slicer configuration key/value pairs) into the G-code file. This can help with printers whose firmware crashes when parsing these comment lines (e.g. Anycubic go-klipper).\n\nNote: the G-code file will no longer contain slicer settings, so importing it back into OrcaSlicer will not restore the configuration.",
    )
    grab_length: list[Annotated[float, Field(ge=0.0)]] = Field(default=[0.0])
    group_algo_with_time: bool = False
    gyroid_optimized: bool = Field(
        default=False,
        description="Tightens the gyroid wave along the Z (vertical) axis at low infill density to shorten the effective vertical column length and improve Z-axis compression buckling resistance. Filament use is preserved. No effect at ~30% sparse infill density and above. Only applies when Sparse infill pattern is set to Gyroid.",
    )
    handle_hotend_as_extruder: bool = False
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
    high_precision_gcode: bool = Field(
        default=False,
        description="Write X, Y, Z, I and J with 4 decimal places instead of 3, and E with 6 instead of 5, to reduce rounding errors in the G-code. With relative E distances, the rounding error of each move is also carried over to the next one. Supports are removed after printing, so they keep the standard precision. This may help stabilize extrusion with small nozzles (e.g. 0.2 mm) and thin layers (e.g. 0.08 mm or less), where each move extrudes so little material that rounding errors matter most. The effect depends strongly on how well the rest of the settings are tuned and may be hard to notice unless the print profile is well calibrated.\n\nThe G-code file becomes about 10 percent larger, which may slow down printers that parse G-code slowly.",
    )
    hole_to_polyhole: bool = Field(
        default=False,
        description="Search for almost-circular holes that span more than one layer and convert the geometry to polyholes. Use the nozzle size and the (biggest) diameter to compute the polyhole.\nSee http://hydraraptor.blogspot.com/2011/02/polyholes.html",
    )
    hole_to_polyhole_max_edges: Annotated[
        int, Field(ge=3.0, le=2147483647.0)
    ] = Field(
        default=50,
        description="Maximum number of polyhole edges\nThis setting limits the amount of edges a polyhole can have",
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
        "ultimaker",
    ] = Field(
        default="octoprint",
        description="Orca Slicer can upload G-code files to a printer host. This field must contain the kind of the host.",
    )
    hot_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[45],
        description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the High Temp Plate.",
    )
    hot_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=-2147483648.0, le=300.0)]
    ] = Field(
        default=[45],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the High Temp Plate.",
    )
    hotend_cooling_rate: list[(float) | None] = Field(default=[2.0])
    hotend_heating_rate: list[(float) | None] = Field(default=[2.0])
    idle_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[0],
        description="Nozzle temperature when the tool is currently not used in multi-tool setups. This is only used when 'Ooze prevention' is active in Print Settings. Set to 0 to disable.",
    )
    imex_carriage_margin: Annotated[float, Field(ge=0.0, le=200.0)] = Field(
        default=0.0,
        description="Non-blocking advisory clearance strip (mm) drawn inside the primary zone at each carriage boundary. Parts placed within this strip will still slice; it is a visual reminder to leave extra clearance near the zone edge.",
    )
    imex_firmware_managed_zones: bool = Field(
        default=False,
        description="When enabled, the slicer emits G-code with the primary zone's contents centered on bed origin (0,0). The printer firmware is responsible for placing copies/mirrors at each physical zone position. Enable only on printers whose firmware applies its own zone offsets in copy/mirror mode (e.g. RepRapFirmware IDEX duplication mode). Has no effect in Primary mode.",
    )
    imex_gantry_count: Annotated[int, Field(ge=1.0, le=2.0)] = Field(
        default=1,
        description="Number of independent Y-axis gantries. 1 for IDEX/single-rail IQEX. 2 for dual-gantry systems (divides bed into rows).",
    )
    imex_head_filament_map: str = Field(
        default="",
        description="Per-plate override mapping physical heads to filament slots (1-based). Empty means each head uses the first filament that the printer's physical extruder map routes to it.",
    )
    imex_mode_active_tools: list[str] = Field(
        default=[],
        description='Tool role assignments for each mode. Format: "idx:P,idx:C,idx:M" where P=Primary, C=Copy, M=Mirror (e.g. "0:P,1:C,2:M,3:M"). Managed by the IDEX/IQEX Modes editor in the Printer preset.',
    )
    imex_mode_gcodes: list[str] = Field(
        default=[],
        description="G-code or macro call to inject at print start for each mode.",
    )
    imex_mode_names: list[str] = Field(
        default=[],
        description="Display names for each user-defined IDEX/IQEX parallel print mode.",
    )
    imex_nozzle_clearance_x: Annotated[float, Field(ge=0.0)] = Field(
        default=30.0,
        description="Distance (mm) from the nozzle to the collision-side carriage edge in X. Used to calculate the width of the collision exclusion strip at each X boundary.",
    )
    imex_nozzle_clearance_y: Annotated[float, Field(ge=0.0)] = Field(
        default=30.0,
        description="Distance (mm) from the nozzle to the collision-side carriage edge in Y. Used to calculate the width of the collision exclusion strip at each Y boundary.",
    )
    imex_parallel_mode: str = Field(
        default="primary",
        description='Name of the active IDEX/IQEX parallel print mode, or "primary" for single-carriage printing. Requires IDEX/IQEX Printer enabled in the Printer preset (Printer → Multimaterial → IDEX/IQEX Configuration).',
    )
    imex_tool_layout: Literal[
        "front-left", "front-right", "rear-left", "rear-right"
    ] = Field(
        default="front-left",
        description="Physical position on the bed where tool T1 is located. Determines how tool indices map to bed zones. For single-gantry setups (IDEX) only left/right matters; for dual-gantry setups (IQEX) all four corners are selectable (front = lower Y / near the operator, rear = higher Y / back of machine).",
    )
    imex_tools_per_gantry: Annotated[int, Field(ge=1.0, le=4.0)] = Field(
        default=2,
        description="Number of independent toolheads per gantry along X. 2 for IDEX-style.",
    )
    imex_viz_theme: Literal[
        "deuteranopia", "high_contrast", "standard", "tritanopia"
    ] = Field(
        default="standard",
        description="Color theme for IDEX/IQEX bed zone visualization. Choose a colorblind-friendly theme if needed.",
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
        description="Automatically combine sparse infill of several layers to print together in order to reduce time. Walls are still printed with original layer height.",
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
    infill_complete_top: bool = Field(
        default=False,
        description="Choose this option if you want to completely fill in the tops of the infill pattern",
    )
    infill_direction: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=45.0,
        description="This is the angle for sparse infill pattern, which controls the start or main direction of lines.",
    )
    infill_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[9.0], description="Jerk for infill."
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
        description="This allows the infill area to be enlarged slightly to overlap with walls for better bonding. The percentage value is relative to the inner wall line width. Set this value to ~10-15% to minimize potential over extrusion and accumulation of material resulting in rough top surfaces.",
    )
    inherits: str = Field(default="", description="Name of parent profile.")
    inherits_group: list[str] = Field(default=[])
    initial_exposure_time: Annotated[float, Field(ge=0.0)] = 15.0
    initial_layer_acceleration: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[300.0],
        description="This is the printing acceleration for the first layer. Using limited acceleration can improve build plate adhesion.",
    )
    initial_layer_fan_speed: list[Annotated[int, Field(ge=-1.0, le=100.0)]] = (
        Field(
            default=[-1],
            description='Sets an exact fan speed for the first layer, overriding all other cooling settings. Useful for protecting 3D-printed toolhead parts (e.g. Voron-style ABS/ASA ducts) from a hot bed. A small amount of airflow cools the ducts down, without using full cooling that may in certain conditions hurt first-layer adhesion.\nFrom the second layer onwards, normal cooling resumes.\nIf "Full fan speed at layer" is also set, the fan ramps smoothly from this value on the first layer up to your target by the chosen layer.\nOnly available when "No cooling for the first" is 0.\nSet to -1 to disable it.',
        )
    )
    initial_layer_height: Annotated[float, Field(ge=0.0)] = 0.3
    initial_layer_infill_speed: list[
        (Annotated[float, Field(ge=1.0)]) | None
    ] = Field(
        default=[60.0],
        description="This is the speed for the first layer except for walls and brim, such as infill, gap fill and support.",
    )
    initial_layer_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[9.0], description="Jerk for the first layer."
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
    initial_layer_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[30.0],
        description="This is the speed for the walls and brim of the first layer.",
    )
    initial_layer_travel_acceleration: list[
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
        default=["100%"],
        description="Travel acceleration of first layer.\nThe percentage value is relative to Travel Acceleration.",
    )
    initial_layer_travel_jerk: list[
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
        default=["100%"],
        description="Travel jerk of first layer.\nThe percentage value is relative to Travel Jerk.",
    )
    initial_layer_travel_speed: list[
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
    ] = Field(default=["100%"], description="Travel speed of the first layer.")
    inner_wall_acceleration: list[(Annotated[float, Field(ge=0.0)]) | None] = (
        Field(default=[10000.0], description="Acceleration of inner walls.")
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
    inner_wall_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[9.0], description="Jerk of inner walls."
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
    inner_wall_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[60.0], description="This is the speed for inner walls."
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
        description="Internal Bridging angle override.\nIf left to zero, the bridging angle will be calculated automatically for each specific bridge.\nOtherwise the provided angle will be used according to:\n - The absolute coordinates\n - The absolute coordinates + Model rotation: If Align directions to model is enabled\n - The optimal automatic angle + this value: If 'Relative Bridge Angle' is enabled\n\nUse 180° for zero absolute angle.",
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
    internal_bridge_speed: list[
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
        default=["150%"],
        description="Speed of internal bridges. If the value is expressed as a percentage, it will be calculated based on the bridge_speed. Default value is 150%.",
    )
    internal_solid_filament_id: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description='Filament to print internal solid infill.\n"Default" uses the active object/part filament.',
    )
    internal_solid_infill_acceleration: list[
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
        default=["100%"],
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
        "spiralinset",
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
    internal_solid_infill_speed: list[
        (Annotated[float, Field(ge=1.0)]) | None
    ] = Field(
        default=[100.0],
        description="This is the speed for internal solid infill, not including the top or bottom surface.",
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
        description="This is the amount of material to be extruded during ironing. It is relative to the flow of normal layer height. Too high a value will result in overextrusion on the surface.",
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
        "spiralinset",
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
        default=0.1,
        description="This is the distance between the lines used for ironing.",
    )
    ironing_speed: Annotated[float, Field(ge=1.0)] = Field(
        default=20.0, description="This is the print speed for ironing lines."
    )
    ironing_type: Literal["no ironing", "solid", "top", "topmost"] = Field(
        default="no ironing",
        description="Ironing uses a small flow to print at the same height of a surface to make flat surfaces smoother. This setting controls which layers are being ironed.",
    )
    is_imex: bool = Field(
        default=False,
        description="Enable parallel printing for printers with multiple independent carriages (IDEX, IQEX, and similar).",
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
        description="This is the height for each layer. Smaller layer heights give greater accuracy but longer printing time.",
    )
    leading_brim_length: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=0.0,
        description="Belt printers only. Extends the brim AHEAD of the object along the belt, on every downhill-facing edge of its contact area - both the object's first contact with the belt and any island that lands later. This apron is laid onto the belt before the object reaches it, so the leading edge has something already stuck down to hold on to.\n\nMeasured on the belt surface, and added on top of Brim width: the brim reaches Brim-object gap + Leading brim length + Brim width ahead of the object. Set Brim-object gap to 0, or the apron will not touch the object it is meant to anchor.\n\nOn a tilted belt each layer lays one strip of the brim, so the thickness of the resulting brim sheet is set by flow rather than by layer height. Use Brim flow ratio to tune it.\n\nSet to 0 to disable.",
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
    machine_bed_mass_Y: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="The machine bed mass load of Y axis"
    )
    machine_end_gcode: str = Field(
        default="M104 S0 ; turn off temperature\nG28 X0  ; home X axis\nM84     ; disable motors\n",
        description="Add end G-code when finishing the entire print.",
    )
    machine_hotend_change_time: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="Time to change hotend."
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
    machine_max_force_Y: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="The allowed maximum output force of Y axis"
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
    machine_max_printed_mass: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0, description="The allowed max printed mass on a plate"
    )
    machine_max_speed_e: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[120.0, 120.0], description="Maximum speed of the E axis"
    )
    machine_max_speed_x: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum speed of the X axis"
    )
    machine_max_speed_y: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[500.0, 200.0], description="Maximum speed of the Y axis"
    )
    machine_max_speed_z: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[12.0, 12.0], description="Maximum speed of the Z axis"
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
    machine_prepare_compensation_time: float = 260.0
    machine_start_gcode: str = Field(
        default="G28 ; home all axes\nG1 Z5 F5000 ; lift nozzle\n",
        description="G-code added when starting a print.",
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
        description="This is the maximum length of bridges that don't need support. Set it to 0 if you want all bridges to be supported, and set it to a very large value if you don't want any bridges to be supported.",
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
        description="Maximum detour distance for avoiding crossing wall: The printer won't detour if the detour distance is larger than this value. Detour length could be specified either as an absolute value or as percentage (for example 50%) of a direct travel path. A value of 0 will disable this.",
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
        description="Adjust this value to prevent short, unclosed walls from being printed, which could increase print time. The value is a multiple of the wall width. Higher values remove more and longer walls.\n\nNOTE: Bottom and top surfaces will not be affected by this value to prevent visual gaps on the outside of the model. Adjust 'One wall threshold' in the 'Walls and surfaces' settings below to adjust the sensitivity of what is considered a top-surface. 'One wall threshold' is only visible if this setting is set above the default value of 0.5, or if single-wall top surfaces is enabled.",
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
        description="If a top surface has to be printed and it's partially covered by another layer, it won't be considered at a top layer where its width is below this value. This can be useful to not let the 'one perimeter on top' trigger on surface that should be covered only by perimeters. This value can be a mm or a % of the perimeter extrusion width.\n\nWarning: If enabled, artifacts can be created if you have some thin features on the next layer, like letters. Set this setting to 0 to remove these artifacts.",
    )
    minimum_sparse_infill_area: Annotated[float, Field(ge=0.0)] = Field(
        default=15.0,
        description="Sparse infill areas which are smaller than this threshold value are replaced by internal solid infill.",
    )
    mmu_segmented_region_interlocking_depth: Annotated[float, Field(ge=0.0)] = (
        Field(
            default=0.0,
            description='Interlocking depth of a segmented region. On every other layer, the segmented region is limited to this depth. It will be ignored if "interlocking_beam" is enabled. Zero disables this feature.',
        )
    )
    mmu_segmented_region_max_width: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Maximum width of a segmented region. A value of 0 disables this feature.",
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
        description="The nozzle's hardness. Zero means no checking for nozzle hardness during slicing.",
    )
    nozzle_temperature: list[Annotated[int, Field(ge=0.0, le=1500.0)]] = Field(
        default=[200], description="Nozzle temperature after the first layer"
    )
    nozzle_temperature_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=1500.0)]
    ] = Field(
        default=[200],
        description="Nozzle temperature for printing the first layer with this filament",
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
        description="The metallic material of the nozzle: This determines the abrasive resistance of the nozzle and what kind of filament can be printed.",
    )
    nozzle_volume: list[(float) | None] = Field(
        default=[0.0],
        description="Volume of nozzle between the filament cutter and the end of the nozzle",
    )
    nozzle_volume_type: list[
        Literal[
            "E3D High Flow",
            "Extra High Flow",
            "High Flow",
            "Hybrid",
            "Standard",
            "TPU High Flow",
        ]
    ] = Field(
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
    outer_wall_acceleration: list[(Annotated[float, Field(ge=0.0)]) | None] = (
        Field(
            default=[500.0],
            description="Acceleration of outer wall: using a lower value can improve quality.",
        )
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
    outer_wall_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[9.0], description="Jerk of outer walls."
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
    outer_wall_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[60.0],
        description="This is the printing speed for the outer walls of parts. These are generally printed slower than inner walls for higher quality.",
    )
    overhang_1_4_speed: list[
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
    ] = Field(default=[0.0])
    overhang_2_4_speed: list[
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
    ] = Field(default=[0.0])
    overhang_3_4_speed: list[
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
    ] = Field(default=[0.0])
    overhang_4_4_speed: list[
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
    ] = Field(default=[0.0])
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
    plugins: list[str] = Field(
        default=[],
        description="Plugin capabilities referenced by this preset, stored as name;uuid;capability.",
    )
    post_process: list[str] = Field(
        default=[],
        description="If you want to process the output G-code through custom scripts, just list their absolute paths here. Separate multiple scripts with a semicolon. Scripts will be passed the absolute path to the G-code file as the first argument, and they can access the Orca Slicer config settings by reading environment variables.",
    )
    precise_outer_wall: bool = Field(
        default=True,
        description="Improve shell precision by adjusting outer wall spacing. This also improves layer consistency.\n\nNote: This option will be ignored for outer-inner or inner-outer-inner wall sequences.",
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
        default=60.0, description="This is the width of prime towers."
    )
    prime_volume: Annotated[float, Field(ge=1.0)] = Field(
        default=45.0,
        description="This is the volume of material to prime the extruder with on the tower.",
    )
    prime_volume_mode: Literal["Default", "Fast", "Saving"] = Field(
        default="Default",
        description="Selects how the wipe-tower prime and flush volumes are computed on multi-extruder printers.",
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
    print_order: Literal["as_obj_list", "best_of", "default", "snake"] = Field(
        default="default",
        description="Order in which object instances are visited within a single layer, which controls how much travel is spent moving between them.\n\nDefault: nearest-neighbor chaining, refined with 2-opt and crossing removal. A good general choice.\nAs object list: instances are printed in the same order as the object list, without any path optimization. Use it when you need a predictable, manually controlled order.\nBest of all (shortest path): every strategy is evaluated and the shortest one is used. The object instance order is decided once for the whole print, while the ordering of individual islands is decided per layer, so different layers may end up using different strategies. Slightly slower to slice.\nSnake: serpentine row-by-row traversal, refined with 2-opt. Well suited to regular grids of many small parts.\n\nWith multiple filaments or tools in the same layer, minimizing tool changes takes priority: objects are grouped by filament first and this setting only orders the instances within each filament group, so the overall sequence may not look like the shortest path across the plate.",
    )
    print_plugin_config_overrides: str = Field(
        default="",
        description="Configuration for the plugin capabilities this preset uses, overriding the global Capabilities configuration. Stored as a raw JSON array and edited through the dialog behind the button, never typed in directly.",
    )
    print_sequence: Literal["by layer", "by object"] = Field(
        default="by layer",
        description="This determines the print sequence, allowing you to print layer-by-layer or object-by-object.",
    )
    print_settings_id: str = ""
    printable_area: list[
        Annotated[tuple[float, float], Field(strict=False)]
    ] = Field(default=[(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)])
    printable_height: Annotated[float, Field(ge=0.0, le=214700.0)] = Field(
        default=100.0,
        description="This is the maximum printable height which is limited by the height of the build area.",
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
    printer_plugin_config_overrides: str = Field(
        default="",
        description="Configuration for the plugin capabilities this preset uses, overriding the global Capabilities configuration. Stored as a raw JSON array and edited through the dialog behind the button, never typed in directly.",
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
        description="Ignore HTTPS certificate revocation checks in the case of missing or offline distribution points. One may want to enable this option for self signed certificates if connection fails.",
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
        default=1.5, description="This expands all raft layers in XY plane."
    )
    raft_first_layer_density: Annotated[float, Field(ge=10.0, le=100.0)] = (
        Field(
            default=90.0,
            description="This is the density of the first raft or support layer.",
        )
    )
    raft_first_layer_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=2.0,
        description="This expands the first raft or support layer to improve bed adhesion.",
    )
    raft_layers: Annotated[int, Field(ge=0.0, le=100.0)] = Field(
        default=0,
        description="Object will be raised by this number of support layers. Use this function to avoid warping when printing ABS.",
    )
    reduce_crossing_wall: bool = Field(
        default=False,
        description="This detours to avoid traveling across walls, which may cause blobs on the surface.",
    )
    reduce_fan_stop_start_freq: list[bool] = Field(
        default=[False],
        description="Enabling this setting means that part cooling fan will never stop entirely and will instead run at least at minimum speed to reduce the frequency of starting and stopping.",
    )
    reduce_infill_retraction: bool = Field(
        default=False,
        description="Don't retract when the travel is entirely within an infill area. That means the oozing can't been seen. This can reduce times of retraction for complex model and save printing time, but make slicing and G-code generating slower.\n\nNote that Z-hop is also not performed in areas where retraction is skipped.",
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
        description="Minimum HRC of nozzle required to print the filament. A value of 0 means no checking of the nozzle's HRC.",
    )
    resolution: Annotated[float, Field(ge=0.0)] = Field(
        default=0.01,
        description="The G-code path is generated after simplifying the contour of models to avoid too many points and G-code lines. Smaller values mean higher resolution and more time required to slice.",
    )
    resonance_avoidance: bool = Field(
        default=False,
        description="By reducing the speed of the outer wall to avoid the resonance zone of the printer, ringing on the surface of the model are avoided.\nPlease turn this option off when testing ringing.",
    )
    retract_after_wipe: list[float] = Field(
        default=[0.0],
        description="This is the length of fast retraction after wipe, relative to retraction length.\nThe value will be clamped by 100% minus the retract amount before the wipe value.",
    )
    retract_before_wipe: list[float] = Field(
        default=[100.0],
        description="This is the length of fast retraction before a wipe, relative to retraction length.",
    )
    retract_length_toolchange: list[float] = Field(
        default=[10.0],
        description="When retraction is triggered before changing tool, filament is pulled back by the specified amount (the length is measured on raw filament, before it enters the extruder).",
    )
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
        default=[False],
        description="This forces a retraction on layer changes.",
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
        description="Enable this to allow the camera on the printer to check the quality of the first layer.",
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
        description="This option sets the printing speed for scarf joints. It is recommended to print scarf joints at a slow speed (less than 100 mm/s). It's also advisable to enable 'Extrusion rate smoothing' if the set speed varies significantly from the speed of the outer or inner walls.\n\nIf the speed specified here is higher than the speed of the outer or inner walls, the printer will default to the slower of the two speeds. When specified as a percentage (e.g., 80%), the speed is calculated based on the respective outer or inner wall speed. The default value is set to 100%.",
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
        description="In order to reduce the visibility of the seam in a closed loop extrusion, the loop is interrupted and shortened by a specified amount.\nThis amount can be specified in millimeters or as a percentage of the nozzle diameter. The default value for this parameter is 10%.",
    )
    seam_position: Literal[
        "aligned", "aligned_back", "back", "nearest", "random"
    ] = Field(
        default="aligned",
        description="This is the starting position for each part of the outer wall.",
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
    separated_infills: bool = Field(
        default=False,
        description="Centers the internal infill of each part on itself, as if it were sliced on its own, instead of on the whole assembly. Parts that touch or overlap are treated as one body and share a center; separate parts (or distinct 3D objects) each get their own.\nUseful when an assembly groups several objects that should each keep a consistent, self-centered infill.\nAdaptive Cubic and Support Cubic always center each part on itself, and Lightning infill is generated for the whole object and is unaffected.",
    )
    set_other_flow_ratios: bool = Field(
        default=False,
        description="Change flow ratios for other extrusion path types.",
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
        description="This is the distance from the skirt to the brim or the object.",
    )
    skirt_height: Annotated[int, Field(ge=-2147483648.0, le=10000.0)] = Field(
        default=1, description="Number of skirt layers: usually only one"
    )
    skirt_loops: Annotated[int, Field(ge=0.0, le=10.0)] = Field(
        default=1,
        description="This is the number of loops for the skirt. 0 means the skirt is disabled.",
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
    slicing_pipeline_plugin: list[str] = Field(
        default=[],
        description="Python plugins invoked at each slicing pipeline step to read and modify intermediate slicing data, including a final G-code post-processing step. Research/experimental.",
    )
    slow_down_for_layer_cooling: list[bool] = Field(
        default=[True],
        description='Enable this option to slow printing speed down to ensure that the final layer time is not shorter than the layer time threshold in "Max fan speed threshold", so that the layer can be cooled for a longer time. This can improve the quality for small details.',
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
    slowdown_for_curled_perimeters: list[(bool) | None] = Field(
        default=[False],
        description="Enable this option to slow down printing in areas where perimeters may have curled upwards.\nFor example, additional slowdown will be applied when printing overhangs on sharp corners like the front of the Benchy hull, reducing curling which compounds over multiple layers.\n\nIt is generally recommended to have this option switched on unless your printer cooling is powerful enough or the print speed is slow enough that perimeter curling does not happen.\nIf printing with a high external perimeter speed, this parameter may introduce wall artifacts when slowing down, due to the potentially large variance in print speeds causing the extruder to be unable to keep up with the requested flow change.\nRoot cause of these artifacts is most likely PA tuning being slightly off, especially when combined with a high PA smooth time.\n\nRecommendations when enabling this option:\n1. Reduce Pressure Advance smooth time to 0.015 - 0.02 so the extruder reacts quickly to the speed changes.\n2. Increase the minimum print speeds to limit the magnitude of the slowdown and reduce the variance between fast and slow segments.\n3. If artifacts still appear, enable Extrusion Rate Smoothing (ERS) to further smooth the flow transitions.\n\nNote: When this option is enabled, overhang perimeters are treated like overhangs, meaning the overhang speed is applied even if the overhanging perimeter is part of a bridge.\nFor example, when the perimeters are 100% overhanging, with no wall supporting them from underneath, the 75% overhang speed will be applied, limited by the bridge speed.",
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
    small_perimeter_speed: list[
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
        default=["50%"],
        description="This separate setting will affect the speed of perimeters having radius <= small_perimeter_threshold (usually holes). If expressed as percentage (for example: 80%) it will be calculated on the outer wall speed setting above.",
    )
    small_perimeter_threshold: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="This sets the threshold for small perimeter length. Default threshold is 0mm.",
    )
    small_support_perimeter_speed: list[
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
        default=["50%"],
        description='Same as "Small perimeters", but for supports. This separate setting will affect the speed of support for areas <= `small_support_perimeter_threshold`. If expressed as a percentage (for example: 80%), it will be calculated on the support or support interface speed setting above.',
    )
    small_support_perimeter_threshold: list[
        (Annotated[float, Field(ge=0.0)]) | None
    ] = Field(
        default=[0.0],
        description="This sets the threshold for small support perimeter length. The default threshold is 0mm.",
    )
    solid_infill_direction: Annotated[float, Field(ge=0.0, le=360.0)] = Field(
        default=45.0,
        description="Angle for solid infill pattern, which controls the start or main direction of line.",
    )
    solid_infill_rotate_template: str = Field(
        default="",
        description="This parameter adds a rotation of solid infill direction to each layer according to the specified template. The template is a comma-separated list of angles in degrees, e.g. '0,90'. The first angle is applied to the first layer, the second angle to the second layer, and so on. If there are more layers than angles, the angles will be repeated.\n\nNote that not all solid infill patterns support rotation.",
    )
    sparse_infill_acceleration: list[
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
        default=["100%"],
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
        "spiralinset",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="crosshatch",
        description="This is the line pattern for internal sparse infill.",
    )
    sparse_infill_rotate_template: str = Field(
        default="",
        description="Rotate the sparse infill direction per layer using a template of angles. Enter comma-separated degrees (e.g., '0,30,60,90'). Angles are applied in order by layer and repeat when the list ends.\n\nAdvanced syntax is supported: '+5' rotates +5° every layer; '+5#5' rotates +5° every 5 layers. See the Wiki for details.\n\nWhen a template is set, the standard infill direction setting is ignored.\n\nNote: some infill patterns (e.g., Gyroid) control rotation themselves; use with care.",
    )
    sparse_infill_smooth_factor: Annotated[float, Field(ge=0.0, le=100.0)] = (
        Field(
            default=0.0,
            description="Controls how strongly sparse infill corners are rounded. 0% keeps the original sharp path, while 100% produces the largest possible curves between adjacent infill lines.",
        )
    )
    sparse_infill_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[100.0],
        description="This is the speed for internal sparse infill.",
    )
    spiral_finishing_flow_ratio: Annotated[float, Field(ge=0.0, le=1.0)] = (
        Field(
            default=0.0,
            description="Sets the finishing flow ratio while ending the spiral. Normally the spiral transition scales the flow ratio from 100% to 0% during the last loop which can in some cases lead to under extrusion at the end of the spiral.",
        )
    )
    spiral_mode: bool = Field(
        default=False,
        description="This enables spiraling, which smooths out the Z moves of the outer contour and turns a solid model into a single walled print with solid bottom layers. The final generated model has no seam.",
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
        description="The start and end points which are from the cutter area to the excess chute.",
    )
    supertack_plate_temp: list[Annotated[int, Field(ge=0.0, le=120.0)]] = Field(
        default=[35],
        description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the Cool Plate SuperTack.",
    )
    supertack_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[35],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the Cool Plate SuperTack.",
    )
    support_air_filtration: bool = Field(
        default=True,
        description="Enable this if the printer supports air filtration\nG-code command: M106 P3 S(0-255)",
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
        default=2.5,
        description="This determines the spacing between support lines.",
    )
    support_base_safety_distance: Annotated[float, Field(ge=0.0, le=10.0)] = 1.0
    support_bottom_interface_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.5,
        description="This is the spacing of bottom interface lines. 0 means solid interface.",
    )
    support_bottom_z_distance: Annotated[float, Field(ge=0.0)] = Field(
        default=0.2,
        description="Z gap between the object and the support bottom. If Support Top Z Distance is 0 and the bottom has interface layers, this value is ignored and the support is printed in direct contact with the object (no gap).",
    )
    support_buildplate_only: bool = False
    support_chamber_temp_control: bool = Field(
        default=True,
        description="This option is enabled if the machine supports controlling the chamber temperature\nG-code command: M141 S(0-255)",
    )
    support_cooling_filter: bool = False
    support_critical_angle: Annotated[float, Field(ge=0.0, le=90.0)] = 45.0
    support_critical_regions_only: bool = Field(
        default=False,
        description="Only create support for critical regions including sharp tail, cantilever, etc.",
    )
    support_expansion: float = Field(
        default=0.0,
        description="Expand (+) or shrink (-) the horizontal span of normal support.",
    )
    support_fast_purge_mode: bool = Field(
        default=False,
        description="Whether this printer supports fast purge mode with optimized temperature and multiplier.",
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
        description="This covers the top contact layer of the supports with loops. It is disabled by default.",
    )
    support_interface_not_for_body: bool = Field(
        default=True,
        description="Avoid using support interface filament to print support base if possible.",
    )
    support_interface_pattern: Literal[
        "auto",
        "concentric",
        "grid",
        "rectilinear",
        "rectilinear_interlaced",
        "spiralinset",
    ] = Field(
        default="auto",
        description="This is the line pattern for support interfaces. The default pattern for non-soluble support interfaces is Rectilinear while the default pattern for soluble support interfaces is Concentric.",
    )
    support_interface_spacing: Annotated[float, Field(ge=0.0)] = Field(
        default=0.5,
        description="Spacing of interface lines. Zero means solid interface.\nForce using solid interface when support ironing is enabled.",
    )
    support_interface_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = (
        Field(
            default=[80.0],
            description="This is the speed for support interfaces.",
        )
    )
    support_interface_top_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=3, description="This is the number of top interface layers."
    )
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
        "spiralinset",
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
        default=0.1,
        description="This is the distance between the lines used for ironing.",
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
            description="This controls the XY separation between an object and its support.",
        )
    )
    support_on_build_plate_only: bool = Field(
        default=False,
        description="This setting only generates supports that begin on the build plate.",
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
    support_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[80.0], description="This is the speed for support."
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
        description="Style and shape of the support.\n\nFor normal support, projecting the supports into a regular grid will create more stable supports (default), while snug support towers will save material and reduce object scarring.\n\nFor tree support, slim and organic style will merge branches more aggressively and save a lot of material (default organic), while hybrid style will create similar structure to normal support under large flat overhangs.",
    )
    support_threshold_angle: Annotated[int, Field(ge=0.0, le=90.0)] = Field(
        default=30,
        description="Support will be generated for overhangs whose slope angle is below the threshold. The smaller this value is, the steeper the overhang that can be printed without support.\n\nNote: If set to 0, normal supports use the Threshold overlap instead, while tree supports fall back to a default value of 30.",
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
        description="The material softens at this temperature, so when the bed temperature is equal to or greater than this, it's highly recommended to open the front door and/or remove the upper glass to avoid clogs.",
    )
    template_custom_gcode: str = Field(
        default="", description="This G-code will be used as a custom code."
    )
    textured_cool_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = (
        Field(
            default=[40],
            description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the Textured Cool Plate.",
        )
    )
    textured_cool_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=120.0)]
    ] = Field(
        default=[40],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the Textured Cool Plate.",
    )
    textured_plate_temp: list[Annotated[int, Field(ge=0.0, le=300.0)]] = Field(
        default=[45],
        description="This is the bed temperature for layers except for the first one. A value of 0 means the filament does not support printing on the Textured PEI Plate.",
    )
    textured_plate_temp_initial_layer: list[
        Annotated[int, Field(ge=0.0, le=300.0)]
    ] = Field(
        default=[45],
        description="This is the bed temperature of the first layer. A value of 0 means the filament does not support printing on the Textured PEI Plate.",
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
        description="If smooth or traditional mode is selected, a timelapse video will be generated for each print. After each layer is printed, a snapshot is taken with the chamber camera. All of these snapshots are composed into a timelapse video when printing completes.\n\nIf smooth mode is selected, the toolhead will move to the excess chute after each layer is printed and then take a snapshot. Since the melt filament may leak from the nozzle during the process of taking a snapshot, a prime tower is required for smooth mode to wipe the nozzle.",
    )
    tool_change_on_wipe_tower: bool = Field(
        default=False,
        description="Force the toolhead to travel to the wipe tower before issuing the tool change command (Tx).\n\nOnly relevant for multi-extruder (multi-toolhead) printers using a Type 2 wipe tower. By default Orca skips the travel on multi-toolhead machines because the firmware handles the head swap, which can result in the Tx command being issued above the printed part. Enable this option if you want the tool change to always be issued above the wipe tower instead.",
    )
    toolchange_cyclic_first_layer: bool = Field(
        default=False,
        description="Applies the cyclic toolchange order to the first layer as well.\nBy default this is disabled, because the first layer is instead ordered for the best bed adhesion: filaments that print small, fragile first-layer features are printed last, so the following tool changes and travel moves are less likely to knock those weakly anchored parts loose. This first-layer order also honors a custom first layer filament sequence when one is set. The cyclic order's benefit (extra tool changes give each layer more time to cool) does not apply to the first layer, which is printed slowly and hot for adhesion.\nEnable this only if you need the exact same tool sequence on every layer, including the first, at the cost of that adhesion optimization.",
    )
    toolchange_cyclic_order: str = Field(
        default="",
        description='Custom filament sequence used by the cyclic toolchange ordering, as filament numbers separated by commas (e.g. "3,2,1,4").\nEach layer prints its filaments following this sequence; filaments not listed are printed last, in ascending order.\nLeave empty to cycle through the filaments in ascending order.',
    )
    toolchange_ordering: Literal["cyclic", "default"] = Field(
        default="default",
        description="Determines the order of tool changes on each layer.\n- Default: Starts with the last used extruder to minimize tool changes.\n- Cyclic: Uses a fixed tool sequence each layer. This sacrifices speed for better surface quality, as the extra toolchanges allow layers more time to cool.",
    )
    top_bottom_infill_wall_overlap: float = Field(
        default=25.0,
        description="Top solid infill area is enlarged slightly to overlap with wall for better bonding and to minimize the appearance of pinholes where the top infill meets the walls. A value of 25-30% is a good starting point, minimizing the appearance of pinholes. The percentage value is relative to the inner wall line width.",
    )
    top_color_penetration_layers: Annotated[
        int, Field(ge=0.0, le=2147483647.0)
    ] = Field(
        default=0,
        description="The number of layers, including the top surface layer, that take the color painted on a top surface. Set to 0 to use the top shell layers. A value larger than the top shell also colors the sparse infill below the painted area.",
    )
    top_layer_direction: Annotated[float, Field(ge=-1.0, le=360.0)] = Field(
        default=-1.0,
        description="Fixed angle for the top solid infill and ironing lines.\nSet to -1 to follow the default solid infill direction.",
    )
    top_shell_layers: Annotated[int, Field(ge=0.0, le=2147483647.0)] = Field(
        default=4,
        description="This is the number of solid layers of top shell, including the top surface layer. When the thickness calculated by this value is thinner than the top shell thickness, the top shell layers will be increased",
    )
    top_shell_thickness: Annotated[float, Field(ge=0.0)] = Field(
        default=0.6,
        description="The number of top solid layers is increased when slicing if the thickness calculated by top shell layers is thinner than this value. This can avoid having too thin a shell when layer height is small. 0 means that this setting is disabled and thickness of top shell is determined simply by the number of top shell layers.",
    )
    top_solid_infill_flow_ratio: list[
        (Annotated[float, Field(ge=0.0, le=2.0)]) | None
    ] = Field(
        default=[1.0],
        description="This factor affects the amount of material for top solid infill. You can decrease it slightly to have smooth surface finish.\n\nThe actual top surface flow used is calculated by multiplying this value with the filament flow ratio, and if set, the object's flow ratio.",
    )
    top_surface_acceleration: list[(Annotated[float, Field(ge=0.0)]) | None] = (
        Field(
            default=[500.0],
            description="This is the acceleration of top surface infill. Using a lower value may improve top surface quality.",
        )
    )
    top_surface_density: Annotated[float, Field(ge=0.0, le=100.0)] = Field(
        default=100.0,
        description="Density of top surface layer. A value of 100% creates a fully solid, smooth top layer. Reducing this value results in a textured top surface, according to the chosen top surface pattern. A value of 0% will result in only the walls on the top layer being created. Intended for aesthetic or functional purposes, not to fix issues such as over-extrusion.",
    )
    top_surface_expansion: Annotated[float, Field(ge=0.0)] = Field(
        default=0.0,
        description="Expands the top surfaces by this distance to connect distinct top surfaces and fill gaps.\nUseful for cases where the top surface is interrupted by a raised feature, such as text on a plane. Expanding it removes the holes beneath these features and creates a continuous path with a better finish for printing on top. The expansion is applied to the original top surface, before any other processing such as bridging or overhang detection.",
    )
    top_surface_expansion_direction: Literal[
        "inward", "inward_and_outward", "outward"
    ] = Field(
        default="inward_and_outward",
        description="Direction in which the top surface expansion grows.\n - Inward grows into the holes and gaps left by features rising from the middle of a top surface.\n - Outward grows the outer edge of the surface, connecting surfaces separated by features that can divide a surface, such as a lattice pattern.\n - Inward and Outward does both.",
    )
    top_surface_expansion_margin: Annotated[float, Field(ge=0.0, le=10.0)] = (
        Field(
            default=0.0,
            description="Using “Top surface expansion” may cause a surface that did not previously touch the model's outer walls to now do so.\nThis can cause contraction marks (such as the hull line) on the outer walls.\nBy adding a small margin, this contraction will not occur directly on the walls, thereby preventing a visible mark.",
        )
    )
    top_surface_filament_id: Annotated[int, Field(ge=0.0, le=2147483647.0)] = (
        Field(
            default=0,
            description='Filament to print top surface.\n"Default" uses the active object/part filament.',
        )
    )
    top_surface_fill_order: Literal["default", "inward", "outward"] = Field(
        default="default",
        description="Direction in which top surfaces are filled when using a center-based pattern (Concentric, Spiral Inset, Archimedean Chords, Octagram Spiral).\nOutward starts at the center of the surface, so any excess material is pushed towards the edge where it is least visible. Inward starts at the edge and ends with the tight curves at the center.\nDefault uses shortest-path ordering, which may run in either direction.",
    )
    top_surface_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[9.0], description="Jerk for top surface."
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
        "spiralinset",
        "supportcubic",
        "tpmsd",
        "tpmsfk",
        "tri-hexagon",
        "triangles",
        "zigzag",
    ] = Field(
        default="monotonicline",
        description="This is the line pattern for top surface infill.",
    )
    top_surface_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[100.0],
        description="This is the speed for solid top surface infill.",
    )
    travel_acceleration: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[10000.0], description="Acceleration of travel moves."
    )
    travel_jerk: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[12.0], description="Jerk for travel."
    )
    travel_slope: list[Annotated[float, Field(ge=1.0, le=90.0)]] = Field(
        default=[3.0],
        description="Traveling angle for Slope and Spiral Z-hop type. Setting it to 90° results in Normal Lift.",
    )
    travel_speed: list[(Annotated[float, Field(ge=1.0)]) | None] = Field(
        default=[120.0],
        description="This is the speed at which traveling is done.",
    )
    travel_speed_z: list[(Annotated[float, Field(ge=0.0)]) | None] = Field(
        default=[0.0]
    )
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
    unsupported_wall_last: bool = Field(
        default=False,
        description="Wall loops that lie entirely in mid air are printed once something can hold them:\nthey are extruded after the other walls of their island, innermost first, whatever the wall order is.\nA loop that only the bridges of this layer can anchor waits until those bridges are printed, while a loop running alongside a supported wall keeps its place before the infill, which needs it as an anchor.",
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
    wait_for_temp_on_wipe_tower: bool = Field(
        default=False,
        description="Pick up the new tool without waiting for it to reach printing temperature, travel to the wipe tower, and wait for the temperature there, right before purging. Ooze from the heat-up lands on the tower instead of the model, and the travel overlaps with the heating.\n\nOnly relevant for multi-extruder (multi-toolhead) printers using a Type 2 wipe tower. The firmware or tool change macro must not wait for the temperature itself. When disabled, the temperature wait is issued right after the tool change command.",
    )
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
        description="The classic wall generator produces walls with constant extrusion width and for very thin areas, gap-fill is used. The Arachne engine produces walls with variable extrusion width.",
    )
    wall_loops: Annotated[int, Field(ge=0.0, le=1000.0)] = Field(
        default=2, description="This is the number of walls per layer."
    )
    wall_maximum_deviation: Annotated[
        float, Field(ge=0.004999999888241291, le=0.05000000074505806)
    ] = Field(
        default=0.02500000037252903,
        description="The maximum deviation allowed when reducing the resolution for the 'Maximum wall resolution' setting. If you increase this, the print will be less accurate, but the G-code will be smaller. 'Maximum wall deviation' limits 'Maximum wall resolution', so if the two conflict, 'Maximum wall deviation' takes precedence.",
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
        description="Print sequence of the internal (inner) and external (outer) walls.\n\nUse Inner/Outer for best overhangs. This is because the overhanging walls can adhere to a neighbouring perimeter while printing. However, this option results in slightly reduced surface quality as the external perimeter is deformed by being squashed to the internal perimeter.\n\nUse Inner/Outer/Inner for the best external surface finish and dimensional accuracy as the external wall is printed undisturbed from an internal perimeter. However, overhang performance will reduce as there is no internal perimeter to print the external wall against. This option requires a minimum of 3 walls to be effective as it prints the internal walls from the 3rd perimeter onwards first, then the external perimeter and, finally, the first internal perimeter. This option is recommended over the Outer/Inner option in most cases.\n\nUse Outer/Inner for the same external wall quality and dimensional accuracy benefits of Inner/Outer/Inner option. However, the Z seams will appear less consistent as the first extrusion of a new layer starts on a visible surface.",
    )
    wall_transition_angle: Annotated[float, Field(ge=1.0, le=59.0)] = Field(
        default=10.0,
        description="When to create transitions between even and odd numbers of walls. A wedge shape with an angle greater than this setting will not have transitions and no walls will be printed in the center to fill the remaining space. Reducing this setting reduces the number and length of these center walls, but may leave gaps or overextrude.",
    )
    wall_transition_filter_deviation: Annotated[float, Field(ge=0.0)] = Field(
        default=25.0,
        description="Prevent transitioning back and forth between one extra wall and one less. This margin extends the range of extrusion widths which follow to [Minimum wall width - margin, 2 * Minimum wall width + margin].\n\nIncreasing this margin reduces the number of transitions, which reduces the number of extrusion starts/stops and travel time. However, large extrusion width variation can lead to under- or overextrusion problems.\n\nIt's expressed as a percentage over nozzle diameter.",
    )
    wall_transition_length: Annotated[float, Field(ge=0.0)] = Field(
        default=100.0,
        description="When transitioning between different numbers of walls as the part becomes thinner, a certain amount of space is allotted to split or join the wall segments. It's expressed as a percentage over nozzle diameter.",
    )
    wipe: list[bool] = Field(
        default=[False],
        description="This moves the nozzle along the last extrusion path when retracting to clean any leaked material on the nozzle. This can minimize blobs when printing a new part after traveling.",
    )
    wipe_before_external_loop: bool = Field(
        default=False,
        description="To minimize visibility of potential overextrusion at the start of an external perimeter when printing with Outer/Inner or Inner/Outer/Inner wall print order, the de-retraction is performed slightly on the inside from the start of the external perimeter. That way any potential over extrusion is hidden from the outside surface.\n\nThis is useful when printing with Outer/Inner or Inner/Outer/Inner wall print order as in these modes it is more likely an external perimeter is printed immediately after a de-retraction move.",
    )
    wipe_distance: list[Annotated[float, Field(ge=0.0)]] = Field(
        default=[1.0],
        description="Describe how long the nozzle will move along the last path when retracting.\n\nDepending on how long the wipe operation lasts, how fast and long the extruder/filament retraction settings are, a retraction move may be needed to retract the remaining filament.\n\nSetting a value in the retract amount before wipe setting below will perform any excess retraction before the wipe, else it will be performed after.",
    )
    wipe_inward: bool = Field(
        default=False,
        description="Applies only to external walls, including hole boundaries. Moves the hot nozzle toward the inner walls during wiping to reduce reheating of freshly printed plastic and seam marks.\n\nEspecially useful at layer heights below 0.1 mm, where wipe marks are more visible.\n\nUses the regular wipe where the outer wall has no adjacent inner wall, such as in single-wall areas, or if no supported inward path can be found, for example at tight corners or seam gaps.",
    )
    wipe_inward_distance: (
        float
        | Annotated[
            str,
            Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$"),
        ]
    ) = Field(
        default="50%",
        description="The distance the wipe path is shifted away from the external perimeter, specified in millimeters or as a percentage of the actual outer-wall extrusion width.\n\nFor example, 50% shifts the path by half of the outer-wall width. The effective offset is limited by both the actual outer-wall width and the available spacing to the adjacent wall, so values above 100% or an equivalent absolute distance have no additional effect. Set to 0 to disable the offset.\n\nWith Outer/Inner or Inner/Outer/Inner wall order, the offset is limited to 50% of the actual outer-wall width because the adjacent inner wall is printed after the outer wall. This also applies to equivalent distances specified in millimeters.",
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
        description="Extra flow used for the purging lines on the wipe tower. This makes the purging lines thicker than they normally would be. The spacing is adjusted automatically.",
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
        description="The maximum print speed when purging in the wipe tower and printing the wipe tower sparse layers. When purging, if the sparse infill speed or calculated speed from the filament max volumetric speed is lower, the lowest will be used instead.\n\nWhen printing the sparse layers, if the sparse infill speed or calculated speed from the filament max volumetric speed is lower, the lowest will be used instead.\n\nIncreasing this speed may affect the tower's stability as well as increase the force with which the nozzle collides with any blobs that may have formed on the wipe tower.\n\nBefore increasing this parameter beyond the default of 90 mm/s, make sure your printer can reliably bridge at the increased speeds and that ooze when tool changing is well controlled.\n\nFor the wipe tower external perimeters the internal perimeter speed is used, also limited by this setting.",
    )
    wipe_tower_no_sparse_layers: bool = Field(
        default=False,
        description="If enabled, the wipe tower will not be printed on layers with no tool changes. On layers with a tool change, extruder will travel downward to print the wipe tower, so the tower ends up below the model and the toolhead has to reach down to it. Layouts where that would collide with an already printed object are rejected. Has no effect with smooth timelapse or clumping detection, which need a tower on every layer.",
    )
    wipe_tower_rib_width: Annotated[float, Field(ge=0.0, le=300.0)] = Field(
        default=8.0,
        description="Rib width is always less than half the prime tower side length.",
    )
    wipe_tower_rotation_angle: float = Field(
        default=0.0,
        description="Wipe tower rotation angle with respect to X axis.",
    )
    wipe_tower_sparse_layers_combination: bool = Field(
        default=False,
        description='If enabled, consecutive layers on which the prime tower has no filament change are printed as a single thicker tower layer instead of one thin layer each, the same way infill combination merges sparse infill. The merged layer is printed at the top of the run, at the height of everything it covers.\n\nOnly whole layers are merged, and never past the maximum layer height of the nozzle printing the tower (three quarters of the nozzle diameter when that is left at 0). Two or more layers therefore have to fit under that limit before anything changes at all: at a 0.2 mm layer height under a 0.3 mm maximum nothing is merged, while at 0.1 mm three layers become one.\n\nUnlike "No sparse layers" the tower keeps following the model, so the toolhead never has to reach down to it. Has no effect with "No sparse layers", smooth timelapse or clumping detection, which need a tower on every layer.',
    )
    wipe_tower_type: Literal["type1", "type2"] = Field(
        default="type2",
        description="Choose the wipe tower implementation for multi-material prints. Type 1 is recommended for Bambu and Qidi printers with a filament cutter. Type 2 offers better compatibility with multi-tool and MMU printers and provide overall better compatibility.",
    )
    wipe_tower_wall_type: Literal["cone", "rectangle", "rib"] = Field(
        default="rib",
        description="Wipe tower outer wall type.\n1. Rectangle: A rectangle with fixed width and height.\n2. Cone: A cone with a fillet at the bottom to help stabilize the wipe tower.\n3. Rib: The default wall type, which adds four ribs to the tower wall for enhanced stability.",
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
        description="Contours of objects will expand or contract in the XY plane by the set value. Positive values make contours bigger and negative values make contours smaller. This function is used to adjust sizes slightly when objects have assembly issues.",
    )
    xy_hole_compensation: float = Field(
        default=0.0,
        description="Holes in objects will expand or contract in the XY plane by the set value. Positive values make holes bigger and negative values make holes smaller. This function is used to adjust sizes slightly when objects have assembly issues.",
    )
    z_hop: list[Annotated[float, Field(ge=0.0, le=5.0)]] = Field(
        default=[0.4],
        description="Whenever there is a retraction, the nozzle is lifted a little to create clearance between the nozzle and the print. This prevents the nozzle from hitting the print when traveling more. Using spiral lines to lift Z can prevent stringing.",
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
            description="Reduce the height of top-surface perimeters to match the model edge height.\nAffects perimeters with a slope greater than this angle (degrees).\nA reasonable value is 35. Set to 0 to disable.",
        )
    )

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


__all__ = ["PrintOptions"]

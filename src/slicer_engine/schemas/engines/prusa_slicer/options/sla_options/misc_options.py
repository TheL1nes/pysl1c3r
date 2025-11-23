from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["MiscOptions"]


class MiscOptions(BasePrusaSlicerOptions):
    # --absolute-correction N
    # Inflate/deflate sliced polygons according to the sign of the correction (mm, default: 0)
    absolute_correction: float | None = None

    # --area-fill N
    # If layer area < area_fill, use 'Below area fill threshold' params. Otherwise, use 'Above' (%, default: 35)
    area_fill: float | None = None

    # --bed-custom-model ABCD
    bed_custom_model: str | None = None

    # --bed-custom-texture ABCD
    bed_custom_texture: str | None = None

    # --bed-shape
    # Bed shape specification (default: 0x0,200x0,200x200,0x200)
    bed_shape: str | Literal["0x0,200x0,200x200,0x200"] | None = None

    # --bottle-cost N
    # Cost per bottle (money, default: 0)
    bottle_cost: float | None = None

    # --bottle-volume N
    # Bottle volume (ml, default: 1000)
    bottle_volume: float | None = None

    # --bottle-weight N
    # Bottle weight (kg, default: 1)
    bottle_weight: float | None = None

    # --branchingsupport-max-bridges-on-pillar N
    # Max number of bridges per pillar (default: 2)
    branchingsupport_max_bridges_on_pillar: int | None = None

    # --branchingsupport-pillar-connection-mode
    # Type of bridge between neighboring pillars (zigzag, cross, dynamic; default: dynamic)
    branchingsupport_pillar_connection_mode: (
        Literal["zigzag", "cross", "dynamic"] | None
    ) = None

    # --delay-after-exposure N
    # Delay after exposure before layer separation (s, default: 0,0)
    delay_after_exposure: float | None = None

    # --delay-before-exposure N
    # Delay before exposure after previous layer separation (s, default: 3,3)
    delay_before_exposure: float | None = None

    # --display-height N
    display_height: int | None = None

    # --display-mirror-x
    display_mirror_x: bool = False

    # --display-mirror-y
    display_mirror_y: bool = False

    # --display-orientation
    display_orientation: Literal["landscape", "portrait"] | None = None

    # --display-pixels-x N
    display_pixels_x: int | None = None

    # --display-pixels-y N
    display_pixels_y: int | None = None

    # --display-width N
    display_width: int | None = None

    # --exposure-time N
    exposure_time: float | None = None

    # --faded-layers N
    faded_layers: int | None = None

    # --fast-tilt-time N
    fast_tilt_time: float | None = None

    # --gamma-correction N
    gamma_correction: float | None = None

    # --high-viscosity-tilt-time N
    high_viscosity_tilt_time: float | None = None

    # --idle-temperature N
    idle_temperature: float | None = None

    # --initial-exposure-time N
    initial_exposure_time: float | None = None

    # --initial-layer-height N
    initial_layer_height: float | None = None

    # --material-colour ABCD
    material_colour: str | None = None

    # --material-correction N
    material_correction: str | None = None

    # --material-correction-x N
    material_correction_x: float | None = None

    # --material-correction-y N
    material_correction_y: float | None = None

    # --material-correction-z N
    material_correction_z: float | None = None

    # --material-density N
    material_density: float | None = None

    # --material-notes ABCD
    material_notes: str | None = None

    # --material-ow-absolute-correction N
    material_ow_absolute_correction: float | None = None

    # --material-ow-branchingsupport-head-front-diameter N
    material_ow_branchingsupport_head_front_diameter: float | None = None

    # --material-ow-branchingsupport-head-penetration N
    material_ow_branchingsupport_head_penetration: float | None = None

    # --material-ow-branchingsupport-head-width N
    material_ow_branchingsupport_head_width: float | None = None

    # --material-ow-branchingsupport-pillar-diameter N
    material_ow_branchingsupport_pillar_diameter: float | None = None

    # --material-ow-elefant-foot-compensation N
    material_ow_elefant_foot_compensation: float | None = None

    # --material-ow-support-head-front-diameter N
    material_ow_support_head_front_diameter: float | None = None
    # --material-ow-support-head-penetration N
    material_ow_support_head_penetration: float | None = None
    # --material-ow-support-head-width N
    material_ow_support_head_width: float | None = None
    # --material-ow-support-pillar-diameter N
    material_ow_support_pillar_diameter: float | None = None
    # --material-ow-support-points-density-relative N
    material_ow_support_points_density_relative: float | None = None
    # --material-print-speed
    material_print_speed: Literal["slow", "fast", "high_viscosity"] | None = (
        None
    )

    # --material-type ABCD
    material_type: (
        Literal["Tough", "Flexible", "Casting", "Dental", "Heat-resistant"]
        | None
    ) = None

    # --max-exposure-time N
    max_exposure_time: float | None = None
    # --max-initial-exposure-time N
    max_initial_exposure_time: float | None = None
    # --max-print-height N
    max_print_height: float | None = None
    # --min-exposure-time N
    min_exposure_time: float | None = None
    # --min-initial-exposure-time N
    min_initial_exposure_time: float | None = None
    # --preset-name ABCD
    preset_name: str | None = None

    # --preset-names ABCD
    preset_names: str | None = None

    # --printer-technology
    printer_technology: Literal["FFF", "SLA"] | None = None

    # --relative-correction N
    relative_correction: str | None = None

    # --relative-correction-x N
    relative_correction_x: float | None = None
    # --relative-correction-y N
    relative_correction_y: float | None = None
    # --relative-correction-z N
    relative_correction_z: float | None = None
    # --sla-archive-format ABCD
    sla_archive_format: str | None = None

    # --sla-output-precision N
    sla_output_precision: float | None = None
    # --slow-tilt-time N
    slow_tilt_time: float | None = None
    # --support-max-bridges-on-pillar N
    support_max_bridges_on_pillar: int | None = None
    # --support-pillar-connection-mode
    support_pillar_connection_mode: (
        Literal["zigzag", "cross", "dynamic"] | None
    ) = None

    # --support-tree-type
    support_tree_type: Literal["default", "branching"] | None = None

    # --thumbnails ABCD
    thumbnails: str | None = None

    # --thumbnails-format
    thumbnails_format: Literal["PNG", "JPG", "QOI"] | None = "PNG"

    # --tilt-down-cycles N
    tilt_down_cycles: int | None = None
    # --tilt-down-delay N
    tilt_down_delay: float | None = None
    # --tilt-down-finish-speed
    tilt_down_finish_speed: str | None = None

    # --tilt-down-initial-speed
    tilt_down_initial_speed: str | None = None

    # --tilt-down-offset-delay N
    tilt_down_offset_delay: float | None = None
    # --tilt-down-offset-steps N
    tilt_down_offset_steps: int | None = None
    # --tilt-up-cycles N
    tilt_up_cycles: int | None = None
    # --tilt-up-delay N
    tilt_up_delay: float | None = None
    # --tilt-up-finish-speed
    tilt_up_finish_speed: str | None = None

    # --tilt-up-initial-speed
    tilt_up_initial_speed: str | None = None

    # --tilt-up-offset-delay N
    tilt_up_offset_delay: float | None = None
    # --tilt-up-offset-steps N
    tilt_up_offset_steps: int | None = None
    # --tower-hop-height N
    tower_hop_height: float | None = None
    # --tower-speed
    tower_speed: str | None = None

    # --use-tilt
    use_tilt: bool | None = True

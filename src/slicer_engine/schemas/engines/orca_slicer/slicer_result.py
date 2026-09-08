from datetime import timedelta
from typing import Literal

from pydantic import BaseModel, Field, FilePath, computed_field, field_validator

from slicer_engine.core import (
    BaseSlicerResult,
    ColorType,
    FloatTupleType,
    IntegerNoneType,
    OrcaSlicerFDMRunStatusEnum,
    ProcentType,
    StringNoneType,
    TimeDeltaType,
)
from slicer_engine.core.utils.strings import FloatListType

__all__ = [
    "OrcaSliceSliceResultSettings",
    "OrcaSlicerSlicePlateResult",
    "OrcaSlicerSlicerResult",
]


class OrcaSliceSliceResultSettings(BaseModel):
    accel_to_decel_enable: bool
    accel_to_decel_factor: ProcentType
    activate_air_filtration: bool
    activate_chamber_temp_control: bool
    adaptive_bed_mesh_margin: bool
    adaptive_pressure_advance: bool
    adaptive_pressure_advance_bridges: bool
    adaptive_pressure_advance_model: str
    adaptive_pressure_advance_overhangs: bool
    additional_cooling_fan_speed: float
    align_infill_direction_to_model: float
    alternate_extra_wall: int
    auxiliary_fan: int
    bbl_calib_mark_logo: bool
    bbl_use_printhost: bool = False
    bed_custom_model: str
    bed_custom_texture: str
    bed_exclude_area: str
    bed_mesh_max: FloatTupleType
    bed_mesh_min: FloatTupleType
    bed_mesh_probe_distance: FloatTupleType
    before_layer_change_gcode: StringNoneType = None
    best_object_pos: FloatTupleType
    bottom_shell_layers: int
    bottom_shell_thickness: int
    bottom_solid_infill_flow_ratio: float
    bottom_surface_density: ProcentType
    bottom_surface_pattern: str
    bridge_acceleration: ProcentType
    bridge_angle: float
    bridge_density: ProcentType
    bridge_flow: float
    bridge_no_support: ProcentType
    bridge_speed: float
    brim_ears_detection_length: int
    brim_ears_max_angle: float
    brim_object_gap: float
    brim_type: str
    brim_width: int
    calib_flowrate_topinfill_special_order: bool
    chamber_temperature: int
    change_extrusion_role_gcode: StringNoneType = None
    change_filament_gcode: StringNoneType = None
    close_fan_the_first_x_layers: int
    compatible_printers_condition: IntegerNoneType = None
    complete_print_exhaust_fan_speed: int
    cool_plate_temp: int
    cool_plate_temp_initial_layer: int
    cooling_tube_length: int
    cooling_tube_retraction: float
    counterbore_hole_bridging: StringNoneType = None
    curr_bed_type: str
    default_acceleration: int
    default_filament_colour: ColorType | None = None
    default_filament_profile: str
    default_jerk: int
    default_junction_deviation: int
    default_print_profile: str
    deretraction_speed: int
    detect_narrow_internal_solid_infill: bool
    detect_overhang_wall: bool
    detect_thin_wall: bool
    different_settings_to_system: str
    disable_m73: bool
    dont_filter_internal_bridges: Literal["enabled", "disabled"] | str
    dont_slow_down_outer_wall: bool
    draft_shield: Literal["enabled", "disabled"] | str
    during_print_exhaust_fan_speed: int
    elefant_foot_compensation: float
    elefant_foot_compensation_layers: bool
    emit_machine_limits_to_gcode: bool
    enable_arc_fitting: bool
    enable_extra_bridge_layer: Literal["enabled", "disabled"] | str
    enable_filament_ramming: bool
    enable_long_retraction_when_cut: int
    enable_overhang_bridge_fan: bool
    enable_overhang_speed: bool
    enable_pressure_advance: bool
    enable_prime_tower: bool
    enable_support: bool
    enforce_support_layers: bool
    eng_plate_temp: int
    eng_plate_temp_initial_layer: int
    ensure_vertical_shell_thickness: (
        Literal["ensure_all", "enabled", "disabled"] | str
    )
    exclude_object: bool
    extra_loading_move: float
    extra_perimeters_on_overhangs: int
    extra_solid_infills: StringNoneType = None
    extruder_clearance_height_to_lid: float
    extruder_clearance_height_to_rod: float
    extruder_clearance_radius: float
    extruder_colour: ColorType
    extruder_offset: str
    extrusion_rate_smoothing_external_perimeter_only: bool
    fan_cooling_layer_time: int
    fan_kickstart: float
    fan_max_speed: float
    fan_min_speed: float
    fan_speedup_overhangs: bool
    fan_speedup_time: float
    filament_colour: ColorType
    filament_cooling_final_speed: float
    filament_cooling_initial_speed: float
    filament_cooling_moves: int
    filament_cost: float
    filament_density: float
    filament_diameter: float
    filament_end_gcode: StringNoneType = None
    filament_flow_ratio: float
    filament_ids: str
    filament_is_support: bool
    filament_loading_speed: int
    filament_loading_speed_start: int
    filament_long_retractions_when_cut: bool
    filament_max_volumetric_speed: float
    filament_minimal_purge_on_wipe_tower: int
    filament_multitool_ramming: bool
    filament_multitool_ramming_flow: float
    filament_multitool_ramming_volume: float
    filament_notes: StringNoneType = None
    filament_ramming_parameters: str
    filament_retraction_distances_when_cut: StringNoneType = None
    filament_settings_id: str
    filament_shrink: ProcentType
    filament_shrinkage_compensation_z: ProcentType
    filament_soluble: bool
    filament_stamping_distance: int
    filament_stamping_loading_speed: int
    filament_start_gcode: StringNoneType = None
    filament_toolchange_delay: int
    filament_type: str
    filament_unloading_speed: int
    filament_unloading_speed_start: int
    filament_vendor: str
    filename_format: str
    fill_multiline: bool
    filter_out_gap_fill: bool
    first_layer_print_sequence: int
    flush_into_infill: bool
    flush_into_objects: bool
    flush_into_support: bool
    flush_multiplier: float
    flush_volumes_matrix: FloatListType
    flush_volumes_vector: FloatListType
    full_fan_speed_layer: int
    fuzzy_skin: Literal["none"] | str
    fuzzy_skin_first_layer: bool
    fuzzy_skin_mode: str
    fuzzy_skin_noise_type: str
    fuzzy_skin_octaves: int
    fuzzy_skin_persistence: float
    fuzzy_skin_point_distance: float
    fuzzy_skin_scale: float
    fuzzy_skin_thickness: float
    gap_fill_target: str
    gap_infill_speed: float
    gcode_add_line_number: bool
    gcode_comments: bool
    gcode_flavor: str
    gcode_label_objects: bool
    has_scarf_joint_seam: bool
    head_wrap_detect_zone: StringNoneType = None
    high_current_on_filament_swap: bool
    hole_to_polyhole: bool
    hole_to_polyhole_threshold: float
    hole_to_polyhole_twisted: int
    host_type: str | None = None
    hot_plate_temp: float
    hot_plate_temp_initial_layer: int
    idle_temperature: float | None = None
    independent_support_layer_height: bool
    infill_anchor: ProcentType
    infill_anchor_max: int
    infill_combination: int
    infill_combination_max_layer_height: ProcentType
    infill_direction: int
    infill_jerk: int
    infill_lock_depth: int
    infill_overhang_angle: float
    infill_shift_step: float
    infill_wall_overlap: ProcentType
    inherits_group: str
    initial_layer_acceleration: int
    initial_layer_infill_speed: int
    initial_layer_jerk: int
    initial_layer_line_width: float
    initial_layer_min_bead_width: ProcentType
    initial_layer_print_height: float
    initial_layer_speed: int
    initial_layer_travel_speed: ProcentType
    inner_wall_acceleration: int
    inner_wall_jerk: int
    inner_wall_line_width: float
    inner_wall_speed: int
    interface_shells: int
    interlocking_beam: bool
    interlocking_beam_layer_count: int
    interlocking_beam_width: float
    interlocking_boundary_avoidance: int
    interlocking_depth: int
    interlocking_orientation: float
    internal_bridge_angle: float
    internal_bridge_density: ProcentType
    internal_bridge_fan_speed: float
    internal_bridge_flow: float
    internal_bridge_speed: ProcentType
    internal_solid_infill_acceleration: ProcentType
    internal_solid_infill_line_width: float
    internal_solid_infill_pattern: str
    internal_solid_infill_speed: int
    ironing_angle: float
    ironing_fan_speed: float
    ironing_flow: ProcentType
    ironing_inset: float
    ironing_pattern: str
    ironing_spacing: float
    ironing_speed: int
    ironing_type: Literal["no ironing", "top"] | str
    is_infill_first: bool
    lateral_lattice_angle_1: int
    lateral_lattice_angle_2: int
    layer_change_gcode: StringNoneType = None
    layer_height: float
    line_width: float
    long_retractions_when_cut: bool
    machine_end_gcode: StringNoneType = None
    machine_load_filament_time: int
    machine_max_acceleration_e: FloatTupleType
    machine_max_acceleration_extruding: FloatTupleType
    machine_max_acceleration_retracting: FloatTupleType
    machine_max_acceleration_travel: FloatTupleType
    machine_max_acceleration_x: FloatTupleType
    machine_max_acceleration_y: FloatTupleType
    machine_max_acceleration_z: FloatTupleType
    machine_max_jerk_e: FloatTupleType
    machine_max_jerk_x: FloatTupleType
    machine_max_jerk_y: FloatTupleType
    machine_max_jerk_z: FloatTupleType
    machine_max_junction_deviation: FloatTupleType
    machine_max_speed_e: FloatTupleType
    machine_max_speed_x: FloatTupleType
    machine_max_speed_y: FloatTupleType
    machine_max_speed_z: FloatTupleType
    machine_min_extruding_rate: FloatTupleType
    machine_min_travel_rate: FloatTupleType
    machine_pause_gcode: StringNoneType = None
    machine_start_gcode: StringNoneType = None
    machine_tool_change_time: bool
    machine_unload_filament_time: int
    make_overhang_printable: int
    make_overhang_printable_angle: int
    make_overhang_printable_hole_size: int
    manual_filament_change: bool
    max_bridge_length: int
    max_layer_height: float
    max_resonance_avoidance_speed: int
    max_travel_detour_distance: int
    max_volumetric_extrusion_rate_slope: int
    max_volumetric_extrusion_rate_slope_segment_length: int
    min_bead_width: ProcentType
    min_feature_size: ProcentType
    min_layer_height: float
    min_length_factor: float
    min_resonance_avoidance_speed: int
    min_skirt_length: float
    min_width_top_surface: ProcentType
    minimum_sparse_infill_area: float
    mmu_segmented_region_interlocking_depth: float | None = None
    mmu_segmented_region_max_width: float | None = None
    notes: StringNoneType = None
    nozzle_diameter: float
    nozzle_height: float
    nozzle_hrc: int
    nozzle_temperature: int
    nozzle_temperature_initial_layer: int
    nozzle_temperature_range_high: int
    nozzle_temperature_range_low: int
    nozzle_type: str
    nozzle_volume: int
    only_one_wall_first_layer: bool
    only_one_wall_top: bool
    ooze_prevention: int
    other_layers_print_sequence: int
    other_layers_print_sequence_nums: int
    outer_wall_acceleration: int
    outer_wall_jerk: int
    outer_wall_line_width: float
    outer_wall_speed: int
    overhang_1_4_speed: int
    overhang_2_4_speed: int
    overhang_3_4_speed: int
    overhang_4_4_speed: int
    overhang_fan_speed: ProcentType
    overhang_fan_threshold: ProcentType
    overhang_reverse: bool
    overhang_reverse_internal_only: bool
    overhang_reverse_threshold: ProcentType
    parking_pos_retraction: int
    pellet_flow_coefficient: float | None = None
    pellet_modded_printer: bool = False
    post_process: StringNoneType = None
    precise_outer_wall: bool
    precise_z_height: bool
    preferred_orientation: str
    preheat_steps: int
    preheat_time: int
    pressure_advance: float
    prime_tower_brim_width: int
    prime_tower_width: int
    prime_volume: int
    print_compatible_printers: str
    print_flow_ratio: float
    print_order: str
    print_sequence: str
    print_settings_id: str
    printable_area: str
    printable_height: float
    printer_model: str
    printer_notes: StringNoneType = None
    printer_settings_id: str
    printer_structure: str
    printer_technology: str
    printer_variant: float
    printhost_authorization_type: str | None = None
    printhost_ssl_ignore_revoke: bool = False
    printing_by_object_gcode: StringNoneType = None
    purge_in_prime_tower: bool
    raft_contact_distance: float
    raft_expansion: float
    raft_first_layer_density: ProcentType
    raft_first_layer_expansion: float
    raft_layers: int | None = Field(ge=0)
    reduce_crossing_wall: int
    reduce_fan_stop_start_freq: bool
    reduce_infill_retraction: bool
    required_nozzle_hrc: int
    resolution: float
    resonance_avoidance: float
    retract_before_wipe: ProcentType
    retract_length_toolchange: float
    retract_lift_above: float
    retract_lift_below: float
    retract_lift_enforce: str
    retract_restart_extra: float
    retract_restart_extra_toolchange: float
    retract_when_changing_layer: bool
    retraction_distances_when_cut: float
    retraction_length: float
    retraction_minimum_travel: float
    retraction_speed: int
    role_based_wipe_speed: bool
    scan_first_layer: bool
    scarf_angle_threshold: float
    scarf_joint_flow_ratio: float
    scarf_joint_speed: ProcentType
    scarf_overhang_threshold: ProcentType
    seam_gap: ProcentType
    seam_position: str
    seam_slope_conditional: bool
    seam_slope_entire_loop: bool
    seam_slope_inner_walls: bool
    seam_slope_min_length: float
    seam_slope_start_height: float
    seam_slope_steps: int
    seam_slope_type: str
    silent_mode: bool
    single_extruder_multi_material: bool
    single_extruder_multi_material_priming: bool
    single_loop_draft_shield: bool
    skeleton_infill_density: ProcentType
    skeleton_infill_line_width: ProcentType
    skin_infill_density: ProcentType
    skin_infill_depth: int
    skin_infill_line_width: ProcentType
    skirt_distance: float
    skirt_height: float
    skirt_loops: int
    skirt_speed: float
    skirt_start_angle: float
    skirt_type: str
    slice_closing_radius: float
    slicing_mode: str
    slow_down_for_layer_cooling: bool
    slow_down_layer_time: int
    slow_down_layers: int
    slow_down_min_speed: float
    slowdown_for_curled_perimeters: int
    small_area_infill_flow_compensation: bool
    small_area_infill_flow_compensation_model: str
    small_perimeter_speed: ProcentType
    small_perimeter_threshold: int
    solid_infill_direction: int
    solid_infill_filament: bool = True
    solid_infill_rotate_template: FloatListType
    sparse_infill_acceleration: ProcentType
    sparse_infill_density: ProcentType
    sparse_infill_filament: bool = True
    sparse_infill_line_width: float
    sparse_infill_pattern: str
    sparse_infill_rotate_template: StringNoneType = None
    sparse_infill_speed: float
    spiral_finishing_flow_ratio: bool
    spiral_mode: bool
    spiral_mode_max_xy_smoothing: ProcentType
    spiral_mode_smooth: bool
    spiral_starting_flow_ratio: float
    staggered_inner_seams: bool
    standby_temperature_delta: int
    start_end_points: str
    supertack_plate_temp: float
    supertack_plate_temp_initial_layer: float
    support_air_filtration: bool
    support_angle: float
    support_base_pattern: str
    support_base_pattern_spacing: float
    support_bottom_interface_spacing: float
    support_bottom_z_distance: float
    support_chamber_temp_control: int
    support_critical_regions_only: bool
    support_expansion: bool
    support_filament: bool
    support_interface_bottom_layers: int
    support_interface_filament: int
    support_interface_loop_pattern: str
    support_interface_not_for_body: bool
    support_interface_pattern: str
    support_interface_spacing: float
    support_interface_speed: float
    support_interface_top_layers: int
    support_ironing: bool
    support_ironing_flow: ProcentType
    support_ironing_pattern: str
    support_ironing_spacing: float
    support_line_width: float
    support_material_interface_fan_speed: int
    support_multi_bed_types: int
    support_object_first_layer_gap: float
    support_object_xy_distance: float
    support_on_build_plate_only: bool
    support_remove_small_overhang: bool
    support_speed: float
    support_style: str
    support_threshold_angle: float
    support_threshold_overlap: ProcentType
    support_top_z_distance: float
    support_type: str
    symmetric_infill_y_axis: bool
    temperature_vitrification: float
    template_custom_gcode: StringNoneType = None
    textured_cool_plate_temp: int
    textured_cool_plate_temp_initial_layer: int
    textured_plate_temp: int
    textured_plate_temp_initial_layer: int
    thick_bridges: bool
    thick_internal_bridges: bool
    thumbnails: str
    thumbnails_format: str | None = None
    time_cost: float
    time_lapse_gcode: StringNoneType = None
    timelapse_type: int
    top_bottom_infill_wall_overlap: ProcentType
    top_shell_layers: int
    top_shell_thickness: int
    top_solid_infill_flow_ratio: float
    top_surface_acceleration: int
    top_surface_density: ProcentType
    top_surface_jerk: int
    top_surface_line_width: float
    top_surface_pattern: str
    top_surface_speed: int
    travel_acceleration: int
    travel_jerk: int
    travel_slope: int
    travel_speed: int
    travel_speed_z: int
    tree_support_adaptive_layer_height: bool = False
    tree_support_angle_slow: int
    tree_support_auto_brim: bool
    tree_support_branch_angle: float
    tree_support_branch_angle_organic: float
    tree_support_branch_diameter: float
    tree_support_branch_diameter_angle: float
    tree_support_branch_diameter_organic: float
    tree_support_branch_distance: float
    tree_support_branch_distance_organic: float
    tree_support_brim_width: float
    tree_support_tip_diameter: float
    tree_support_top_rate: ProcentType
    tree_support_wall_count: int
    upward_compatible_machine: str
    use_firmware_retraction: bool
    use_relative_e_distances: bool
    wall_direction: str
    wall_distribution_count: int
    wall_filament: int = 1
    wall_generator: Literal["arachne", "classic"] | str
    wall_loops: int
    wall_sequence: str
    wall_transition_angle: float
    wall_transition_filter_deviation: ProcentType
    wall_transition_length: ProcentType
    wipe: bool
    wipe_before_external_loop: bool
    wipe_distance: float
    wipe_on_loops: bool
    wipe_speed: ProcentType
    wipe_tower_bridging: int
    wipe_tower_cone_angle: int
    wipe_tower_extra_flow: ProcentType
    wipe_tower_extra_rib_length: float
    wipe_tower_extra_spacing: ProcentType
    wipe_tower_filament: bool
    wipe_tower_fillet_wall: int
    wipe_tower_max_purge_speed: float
    wipe_tower_no_sparse_layers: int
    wipe_tower_rib_width: float
    wipe_tower_rotation_angle: float
    wipe_tower_wall_type: str
    wipe_tower_x: FloatListType
    wipe_tower_y: FloatListType
    wiping_volumes_extruders: FloatListType
    xy_contour_compensation: float
    xy_hole_compensation: float
    z_hop: float
    z_hop_types: str
    z_offset: float
    first_layer_bed_temperature: float
    first_layer_temperature: float
    external_perimeters_extrusion_width: str
    perimeters_extrusion_width: str
    infill_extrusion_width: str
    solid_infill_extrusion_width: str
    top_infill_extrusion_width: str
    first_layer_extrusion_width: str

    @field_validator("machine_max_junction_deviation", mode="before")
    @classmethod
    def normalize_junction_deviation(cls, value: object) -> object:
        # Orca 2.4 emits one limit; earlier versions emit the two-axis pair.
        if isinstance(value, str) and "," not in value and "x" not in value:
            return f"{value},{value}"
        return value


class OrcaSlicerSlicePlateResult(BaseModel):
    estimated_first_layer_printing_time_normal_mode: TimeDeltaType
    estimated_time: TimeDeltaType
    model_printing_time: TimeDeltaType

    filament_used_cm3: float
    filament_used_mm: float
    filament_used_g: float = 0
    filament_cost_value: float = 0

    gcode_path: FilePath

    slice_settings: OrcaSliceSliceResultSettings


class OrcaSlicerSlicerResult(BaseSlicerResult):
    plates: list[OrcaSlicerSlicePlateResult]
    slicer_run_steps: list[OrcaSlicerFDMRunStatusEnum]
    slicer_run_warnings: dict[OrcaSlicerFDMRunStatusEnum, str]
    slice_time: timedelta

    @computed_field(return_type=timedelta | None)
    @property
    def total_estimated_first_layer_printing_time_normal_mode(
        self,
    ) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.estimated_first_layer_printing_time_normal_mode.total_seconds()
                    for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=timedelta | None)
    @property
    def total_estimated_time(self) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.estimated_time.total_seconds() for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=timedelta | None)
    @property
    def total_model_printing_time(self) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.model_printing_time.total_seconds() for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_cm3(self) -> float | None:
        return (
            sum(x.filament_used_cm3 for x in self.plates)
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_mm(self) -> float | None:
        return (
            sum(x.filament_used_mm for x in self.plates)
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_g(self) -> float | None:
        return (
            sum(x.filament_used_g for x in self.plates) if self.plates else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_cost_value(self) -> float | None:
        return (
            sum(x.filament_cost_value for x in self.plates)
            if self.plates
            else None
        )

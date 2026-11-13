from pydantic import validate_call

from .settings import DragonfruitSlicerSettings

__all__ = ["photon_mono_m7_max_standard_resin", "sonic_mega_8k_v2"]


@validate_call
def photon_mono_m7_max_standard_resin(
    *,
    material_density_g_ml: float,
    wait_before_exposure_s: float,
    wait_after_exposure_s: float,
    auto_supports: bool = True,
) -> DragonfruitSlicerSettings:
    return DragonfruitSlicerSettings(
        build_width_mm=298,
        build_depth_mm=164,
        layer_height_mm=0.05,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=5,
        lift_distance_mm=8,
        lift_speed_mm_min=360,
        retract_speed_mm_min=360,
        material_density_g_ml=material_density_g_ml,
        wait_before_exposure_s=wait_before_exposure_s,
        wait_after_exposure_s=wait_after_exposure_s,
        auto_supports=auto_supports,
    )


@validate_call
def sonic_mega_8k_v2(
    *,
    material_density_g_ml: float,
    exposure_time_s: float,
    bottom_exposure_time_s: float,
    bottom_layer_count: int,
    lift_distance_mm: float,
    lift_speed_mm_min: float,
    retract_speed_mm_min: float,
    wait_before_exposure_s: float,
    wait_after_exposure_s: float,
    auto_supports: bool = True,
) -> DragonfruitSlicerSettings:
    return DragonfruitSlicerSettings(
        build_width_mm=330.24,
        build_depth_mm=185.76,
        layer_height_mm=0.05,
        material_density_g_ml=material_density_g_ml,
        exposure_time_s=exposure_time_s,
        bottom_exposure_time_s=bottom_exposure_time_s,
        bottom_layer_count=bottom_layer_count,
        lift_distance_mm=lift_distance_mm,
        lift_speed_mm_min=lift_speed_mm_min,
        retract_speed_mm_min=retract_speed_mm_min,
        wait_before_exposure_s=wait_before_exposure_s,
        wait_after_exposure_s=wait_after_exposure_s,
        auto_supports=auto_supports,
    )

from .settings import DragonfruitSlicerSettings

__all__ = ["photon_mono_m7_max_standard_resin", "sonic_mega_8k_v2"]


def photon_mono_m7_max_standard_resin(
    *,
    material_density_g_ml: float,
    wait_before_exposure_s: float,
    wait_after_exposure_s: float,
) -> DragonfruitSlicerSettings:
    return DragonfruitSlicerSettings(
        build_width_mm=297.5,
        build_depth_mm=164,
        max_print_height_mm=300,
        layer_height_mm=0.05,
        material_density_g_ml=material_density_g_ml,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=5,
        lift_distance_mm=8,
        lift_speed_mm_min=360,
        retract_speed_mm_min=360,
        wait_before_exposure_s=wait_before_exposure_s,
        wait_after_exposure_s=wait_after_exposure_s,
    )


def sonic_mega_8k_v2(
    settings: DragonfruitSlicerSettings,
) -> DragonfruitSlicerSettings:
    configured = settings.model_copy()
    configured.build_width_mm = 330.24
    configured.build_depth_mm = 185.76
    configured.max_print_height_mm = 400
    return configured

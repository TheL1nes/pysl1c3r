from .settings import DragonfruitSlicerSettings

__all__ = [
    "get_photon_mono_m7_max_standard_resin_settings",
    "get_sonic_mega_8k_v2_settings",
]


def get_photon_mono_m7_max_standard_resin_settings(
    *, material_density_g_ml: float, wait_before_exposure_s: float
) -> DragonfruitSlicerSettings:
    return DragonfruitSlicerSettings(
        build_width_mm=298,
        build_depth_mm=164,
        build_height_mm=300,
        layer_height_mm=0.05,
        material_density_g_ml=material_density_g_ml,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=5,
        lift_distance_mm=8,
        lift_speed_mm_min=360,
        retract_speed_mm_min=360,
        wait_before_exposure_s=wait_before_exposure_s,
    )


def get_sonic_mega_8k_v2_settings(
    settings: DragonfruitSlicerSettings,
) -> DragonfruitSlicerSettings:
    return settings.model_copy(
        update={
            "build_width_mm": 330.24,
            "build_depth_mm": 185.76,
            "build_height_mm": 400,
        }
    )

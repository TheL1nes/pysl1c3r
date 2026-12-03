from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    get_printer_settings,
)

__all__: list[str] = []


def test_photon_standard_resin_profile() -> None:
    # given
    density = 1.13
    wait_before_exposure = 1
    # when
    settings = get_printer_settings(
        "photon_mono_m7_max",
        DragonfruitSlicerSettings(
            material_density_g_ml=density,
            wait_before_exposure_s=wait_before_exposure,
        ),
    )
    # then
    assert (
        settings.build_width_mm,
        settings.build_depth_mm,
        settings.build_height_mm,
    ) == (298, 164, 300)
    assert (
        settings.layer_height_mm,
        settings.exposure_time_s,
        settings.bottom_exposure_time_s,
        settings.bottom_layer_count,
    ) == (0.05, 2, 30, 5)
    assert (
        settings.lift_distance_mm,
        settings.lift_speed_mm_min,
        settings.retract_speed_mm_min,
    ) == (8, 360, 360)
    assert (
        settings.material_density_g_ml,
        settings.wait_before_exposure_s,
    ) == (density, wait_before_exposure)


def test_phrozen_profile_preserves_user_settings() -> None:
    # given
    settings = DragonfruitSlicerSettings(
        exposure_time_s=4, material_density_g_ml=1.13
    )
    # when
    result = get_printer_settings("sonic_mega_8k_v2", settings)
    # then
    assert (
        result.build_width_mm,
        result.build_depth_mm,
        result.build_height_mm,
    ) == (330.24, 185.76, 400)
    assert (result.exposure_time_s, result.material_density_g_ml) == (4, 1.13)
    assert settings.build_width_mm != result.build_width_mm

import pytest
from pydantic import ValidationError

from pysl1c3r.schemas.engines.dragonfruit.profiles import (
    photon_mono_m7_max_standard_resin,
    sonic_mega_8k_v2,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
)

__all__: list[str] = []


def test_photon_m7_max_standard_resin():
    settings = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.13,
        wait_before_exposure_s=0.5,
        wait_after_exposure_s=1.25,
    )
    assert (settings.build_width_mm, settings.build_depth_mm) == (297.5, 164)
    assert settings.max_print_height_mm == 300
    assert settings.layer_height_mm == 0.05
    assert (settings.exposure_time_s, settings.bottom_exposure_time_s) == (
        2,
        30,
    )
    assert settings.bottom_layer_count == 5
    assert (settings.lift_distance_mm, settings.lift_speed_mm_min) == (8, 360)
    assert settings.retract_speed_mm_min == 360
    assert settings.material_density_g_ml == 1.13
    assert settings.wait_before_exposure_s == 0.5
    assert settings.wait_after_exposure_s == 1.25

    with pytest.raises(ValidationError):
        photon_mono_m7_max_standard_resin(
            material_density_g_ml=0,
            wait_before_exposure_s=0.5,
            wait_after_exposure_s=1.25,
        )
    with pytest.raises(ValidationError):
        photon_mono_m7_max_standard_resin(
            material_density_g_ml=1.13,
            wait_before_exposure_s=0.5,
            wait_after_exposure_s=-1,
        )


def test_sonic_mega_8k_v2_preserves_material_settings():
    original = DragonfruitSlicerSettings(
        exposure_time_s=3.5, material_density_g_ml=1.13
    )
    settings = sonic_mega_8k_v2(original)
    assert (settings.build_width_mm, settings.build_depth_mm) == (
        330.24,
        185.76,
    )
    assert settings.max_print_height_mm == 400
    assert settings.exposure_time_s == 3.5
    assert settings.material_density_g_ml == 1.13
    assert original.build_width_mm == 218
    assert original.max_print_height_mm is None

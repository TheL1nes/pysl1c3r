import pytest
from pydantic import ValidationError

from pysl1c3r.schemas.engines.dragonfruit.profiles import (
    photon_mono_m7_max_standard_resin,
)


def test_photon_m7_max_standard_resin():
    settings = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.13, wait_before_exposure_s=0.5
    )
    assert (settings.build_width_mm, settings.build_depth_mm) == (298, 164)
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

    with pytest.raises(ValidationError):
        photon_mono_m7_max_standard_resin(
            material_density_g_ml=0, wait_before_exposure_s=0.5
        )

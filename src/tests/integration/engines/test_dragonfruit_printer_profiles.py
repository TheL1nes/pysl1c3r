import struct
from inspect import Parameter, signature
from pathlib import Path

import pytest
from pydantic import ValidationError

from pysl1c3r import DragonfruitSlicer
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    photon_mono_m7_max_standard_resin,
    sonic_mega_8k_v2,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def test_printer_profiles_require_unverified_parameters() -> None:
    assert {
        name
        for name, param in signature(
            photon_mono_m7_max_standard_resin
        ).parameters.items()
        if param.default is Parameter.empty
    } == {
        "material_density_g_ml",
        "wait_before_exposure_s",
        "wait_after_exposure_s",
    }
    with pytest.raises(ValidationError):
        photon_mono_m7_max_standard_resin(
            material_density_g_ml=0,
            wait_before_exposure_s=1,
            wait_after_exposure_s=2,
        )
    photon = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.13,
        wait_before_exposure_s=1,
        wait_after_exposure_s=2,
    )
    assert (
        photon.build_width_mm,
        photon.build_depth_mm,
        photon.layer_height_mm,
    ) == (
        298,
        164,
        0.05,
    )
    assert (
        photon.exposure_time_s,
        photon.bottom_exposure_time_s,
        photon.bottom_layer_count,
        photon.lift_distance_mm,
        photon.lift_speed_mm_min,
        photon.retract_speed_mm_min,
    ) == (2, 30, 5, 8, 360, 360)
    assert {
        name
        for name, param in signature(sonic_mega_8k_v2).parameters.items()
        if param.default is Parameter.empty
    } == {
        "material_density_g_ml",
        "exposure_time_s",
        "bottom_exposure_time_s",
        "bottom_layer_count",
        "lift_distance_mm",
        "lift_speed_mm_min",
        "retract_speed_mm_min",
        "wait_before_exposure_s",
        "wait_after_exposure_s",
    }


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "settings",
    [
        photon_mono_m7_max_standard_resin(
            material_density_g_ml=1.13,
            wait_before_exposure_s=1,
            wait_after_exposure_s=2,
            auto_supports=False,
        ),
        sonic_mega_8k_v2(
            material_density_g_ml=1.13,
            exposure_time_s=3.5,
            bottom_exposure_time_s=30,
            bottom_layer_count=5,
            lift_distance_mm=8,
            lift_speed_mm_min=60,
            retract_speed_mm_min=150,
            wait_before_exposure_s=1,
            wait_after_exposure_s=2,
            auto_supports=False,
        ),
    ],
)
def test_printer_settings_drive_native_estimate(
    tmp_path: Path,
    settings: DragonfruitSlicerSettings,
) -> None:
    model = tmp_path / "cube.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 1))
    )
    if settings.build_width_mm == 330.24:
        assert (
            settings.build_width_mm,
            settings.build_depth_mm,
            settings.layer_height_mm,
        ) == (
            330.24,
            185.76,
            0.05,
        )
    result = DragonfruitSlicer(slicer_settings=settings).estimate(model)
    assert result.layers == 20
    assert result.material_g == pytest.approx(0.113, abs=1e-6)
    travel = (
        60
        * settings.lift_distance_mm
        * (1 / settings.lift_speed_mm_min + 1 / settings.retract_speed_mm_min)
    )
    expected = (
        5 * settings.bottom_exposure_time_s
        + 15 * settings.exposure_time_s
        + 20
        * (
            travel
            + settings.wait_before_exposure_s
            + settings.wait_after_exposure_s
        )
    )
    assert result.estimated_print_time == pytest.approx(expected)

import struct
from pathlib import Path

import pytest

from pysl1c3r import DragonfruitSlicer
from pysl1c3r.core import BuildPlateExceededError
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
    photon_mono_m7_max_standard_resin,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_dragonfruit_build_volume_without_slicing(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    original = file.read_bytes()
    engine = DragonfruitSlicer()
    settings = DragonfruitSliceSettings(
        estimate=EstimateSettings(
            build_width_mm=10, build_depth_mm=20, auto_supports=True
        )
    )
    report = engine.validate_build_volume(file, settings=settings)
    assert not report.fits
    assert report.checked == ("bed_shape",)
    assert "max_print_height" in report.skipped
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(file, settings=settings)

    settings.estimate = EstimateSettings(
        build_width_mm=10, build_depth_mm=20, auto_supports=False
    )
    assert engine.validate_build_volume(file, settings=settings).fits
    assert engine.estimate(file, settings=settings).material_g > 0
    assert file.read_bytes() == original
    assert list(tmp_path.iterdir()) == [file]

    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (8.000004, 8, 2))
    )
    settings.estimate = EstimateSettings(
        build_width_mm=8, build_depth_mm=20, auto_supports=False
    )
    assert engine.validate_build_volume(file, settings=settings).fits
    assert engine.estimate(file, settings=settings).material_g > 0


@pytest.mark.native_slicer
def test_dragonfruit_height_includes_support_elevation(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    engine = DragonfruitSlicer()
    settings = DragonfruitSliceSettings(
        estimate=EstimateSettings(
            max_print_height_mm=6,
            object_elevation_mm=5,
            auto_supports=True,
        )
    )
    report = engine.validate_build_volume(file, settings=settings)
    assert not report.fits
    assert "max_print_height" in report.checked
    assert "max_print_height" not in report.skipped
    assert not engine.validate_model_configuration(
        file, settings=settings
    ).valid
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(file, settings=settings)
    settings.output = tmp_path
    with pytest.raises(BuildPlateExceededError):
        engine.slice(file, settings=settings)
    assert list(tmp_path.iterdir()) == [file]

    assert settings.estimate is not None
    settings.estimate.max_print_height_mm = 7
    assert engine.validate_build_volume(file, settings=settings).fits
    assert engine.validate_model_configuration(file, settings=settings).valid
    settings.estimate.auto_supports = False
    settings.estimate.max_print_height_mm = 2
    assert engine.validate_build_volume(file, settings=settings).fits

    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (8, 8, 2.01))
    )
    settings.estimate.max_print_height_mm = 2.02
    assert not engine.validate_build_volume(file, settings=settings).fits
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(file, settings=settings)
    settings.estimate.max_print_height_mm = 2.05
    assert engine.validate_build_volume(file, settings=settings).fits
    assert engine.estimate(file, settings=settings).layers == 41


@pytest.mark.native_slicer
def test_photon_profile_uses_manual_build_width(tmp_path: Path):
    file = tmp_path / "box.stl"
    profile = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.1,
        wait_before_exposure_s=0.5,
        wait_after_exposure_s=0,
    )
    profile.auto_supports = False
    engine = DragonfruitSlicer(slicer_settings=profile)
    for width, fits in ((297.4, True), (297.75, False)):
        file.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (width, 1, 1))
        )
        assert engine.validate_build_volume(file).fits is fits

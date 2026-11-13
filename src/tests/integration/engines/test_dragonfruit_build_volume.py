import struct
from pathlib import Path

import pytest

from slicer_engine import DragonfruitSlicer
from slicer_engine.core import BuildPlateExceededError
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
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

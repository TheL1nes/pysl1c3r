import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.orca_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_build_volume_without_slicing(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 20))
    )
    original = file.read_bytes()
    options = PrintOptions(
        printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
        printable_height=30,
        bed_exclude_area=[],
    )
    settings = OrcaSlicerBBLSliceSettings(options=options, outputdir=tmp_path)
    engine = OrcaSlicer()
    report = engine.validate_build_volume(file, settings=settings)
    assert report.fits
    assert report.checked == ("bed_shape", "max_print_height", "excluded_areas")
    assert report.skipped == ("geometry", "supports", "material", "arrangement")
    options.printable_height = 10
    assert not engine.validate_build_volume(file, settings=settings).fits
    options.printable_height = 30
    options.bed_exclude_area = [(0, 0), (20, 0), (20, 40), (0, 40)]
    assert not engine.validate_build_volume(file, settings=settings).fits
    options.bed_exclude_area = [(0, 0), (5, 0), (5, 5), (0, 5)]
    assert engine.validate_build_volume(file, settings=settings).fits
    assert file.read_bytes() == original
    assert list(tmp_path.iterdir()) == [file]
    settings.transform_options = TransformOptions(scale=2)
    with pytest.raises(ValueError, match="transforms"):
        engine.validate_build_volume(file, settings=settings)
    settings.transform_options = TransformOptions()
    settings.plate_id = 1
    with pytest.raises(ValueError, match="plate selection"):
        engine.validate_build_volume(file, settings=settings)


@pytest.mark.native_slicer
def test_orca_exclusion_inside_concave_footprint(tmp_path: Path):
    file = tmp_path / "concave.stl"
    triangles = (
        box_triangles((0, 0, 0), (5, 20, 2))
        + box_triangles((15, 0, 0), (20, 20, 2))
        + box_triangles((5, 0, 0), (15, 5, 2))
    )
    file.write_bytes(bytes(80) + struct.pack("<I", 36) + triangles)
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=PrintOptions(
            printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
            printable_height=30,
            bed_exclude_area=[(17, 20), (23, 20), (23, 25), (17, 25)],
        ),
    )
    assert OrcaSlicer().validate_build_volume(file, settings=settings).fits

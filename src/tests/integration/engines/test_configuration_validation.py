import struct
from pathlib import Path

import pytest

from slicer_engine import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
)
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.fixture
def model(tmp_path: Path) -> Path:
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 8))
    )
    return file


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "engine_type",
    [PrusaSlicer, PrusaSlicerSLA],
)
def test_prusa_configuration(
    model: Path,
    engine_type: type[PrusaSlicer] | type[PrusaSlicerSLA],
) -> None:
    engine = engine_type()
    options = PrusaOptions(max_print_height=5)
    if isinstance(engine, PrusaSlicer):
        report = engine.validate_configuration(
            model,
            settings=PSFDMSliceSettings(output=model.parent, options=options),
        )
    else:
        report = engine.validate_configuration(
            model,
            settings=PSSLASliceSettings(output=model.parent, options=options),
        )
    assert not report.fits and not report.print_checked
    assert "build volume" in report.error


@pytest.mark.native_slicer
def test_prusa_incompatible_settings(model: Path) -> None:
    settings = PSFDMSliceSettings(
        output=model.parent,
        options=PrusaOptions(
            avoid_crossing_perimeters=True, avoid_crossing_curled_overhangs=True
        ),
    )
    report = PrusaSlicer().validate_configuration(model, settings=settings)
    assert report.fits and report.print_checked
    assert "crossing" in report.error.lower()


@pytest.mark.native_slicer
def test_orca_excluded_area(model: Path) -> None:
    options = OrcaOptions(
        printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
        printable_height=30,
        bed_exclude_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
    )
    settings = OrcaSlicerBBLSliceSettings(options=options)
    report = OrcaSlicer().validate_configuration(model, settings=settings)
    assert not report.fits and not report.print_checked
    options.bed_exclude_area = []
    report = OrcaSlicer().validate_configuration(model, settings=settings)
    assert report.fits and report.print_checked


@pytest.mark.native_slicer
def test_dragonfruit_height(model: Path) -> None:
    engine = DragonfruitSlicer()
    estimate = EstimateSettings(build_height_mm=10, object_elevation_mm=5)
    settings = DragonfruitSliceSettings(estimate=estimate)
    report = engine.validate_configuration(model, settings=settings)
    assert not report.fits and "height" not in report.skipped
    estimate.build_height_mm = 20
    assert engine.validate_configuration(model, settings=settings).fits
    estimate.build_height_mm = None
    assert (
        "height"
        in engine.validate_configuration(model, settings=settings).skipped
    )

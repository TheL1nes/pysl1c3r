import struct
from pathlib import Path

import pytest

from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def validate_volume(
    engine: PrusaSlicer | PrusaSlicerSLA,
    file: Path,
    options: PrintOptions,
    transform: TransformOptions | None = None,
    plate_id: int | None = None,
) -> BuildVolumeValidation:
    if isinstance(engine, PrusaSlicer):
        settings = PSFDMSliceSettings(
            output=file.parent,
            options=options,
            transform_options=transform,
            plate_id=plate_id,
        )
        return engine.validate_build_volume(file, settings=settings)
    sla_settings = PSSLASliceSettings(
        output=file.parent,
        options=options,
        transform_options=transform,
        plate_id=plate_id,
    )
    return engine.validate_build_volume(file, settings=sla_settings)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, PrusaSlicerSLA])
def test_prusa_build_volume_without_slicing(
    engine_type: type[PrusaSlicer] | type[PrusaSlicerSLA], tmp_path: Path
):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 20))
    )
    original = file.read_bytes()
    engine = engine_type()
    bed: list[tuple[float, float]] = [(0, 0), (40, 0), (40, 40), (0, 40)]
    options = PrintOptions(bed_shape=bed, max_print_height=30)
    result = validate_volume(engine, file, options)
    assert result.fits
    assert result.checked == ("bed_shape", "max_print_height")
    assert result.skipped == ("geometry", "supports", "material", "arrangement")
    options.max_print_height = 10
    assert not validate_volume(engine, file, options).fits
    options.max_print_height = 30
    options.bed_shape = [(0, 0), (40, 0), (0, 40)]
    assert not validate_volume(engine, file, options).fits
    assert file.read_bytes() == original
    assert list(tmp_path.iterdir()) == [file]

    with pytest.raises(ValueError, match="transforms"):
        validate_volume(engine, file, options, TransformOptions(scale=2))
    with pytest.raises(ValueError, match="plate selection"):
        validate_volume(engine, file, options, plate_id=1)


@pytest.mark.native_slicer
def test_prusa_build_volume_uses_profile_with_overrides(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 20))
    )
    settings = PSFDMSliceSettings(
        output=tmp_path,
        printer_profile="Bambu Lab P1P",
        options=PrintOptions(max_print_height=10),
    )
    assert not PrusaSlicer().validate_build_volume(file, settings=settings).fits

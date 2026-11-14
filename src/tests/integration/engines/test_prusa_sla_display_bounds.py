import io
import struct
from pathlib import Path
from typing import Literal
from zipfile import ZipFile

import pytest
from PIL import Image

from pysl1c3r import PrusaSlicerSLA
from pysl1c3r.core import BuildPlateExceededError
from pysl1c3r.schemas.engines.prusa_slicer import PSSLASliceSettings
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.prusa_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize("orientation", ["landscape", "portrait"])
def test_sla_display_bounds(
    orientation: Literal["landscape", "portrait"], tmp_path: Path
) -> None:
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (25, 3, 2))
    )
    slicer = PrusaSlicerSLA()
    options = PrintOptions(
        sla_archive_format="SL1",
        display_width=30,
        display_height=20,
        display_pixels_x=100,
        display_pixels_y=100,
        display_orientation=orientation,
        layer_height=0.1,
        initial_layer_height=0.1,
        supports_enable=False,
        pad_enable=False,
    )
    settings = PSSLASliceSettings(output=tmp_path, options=options)
    assert not slicer.validate_build_volume(model, settings=settings).fits
    with pytest.raises(BuildPlateExceededError, match="SLA display"):
        slicer.estimate(model, settings=settings)
    with pytest.raises(BuildPlateExceededError, match="SLA display"):
        slicer.slice(model, settings=settings)

    settings.transform_options = TransformOptions(center=(15, 10))
    assert slicer.validate_build_volume(model, settings=settings).fits
    assert slicer.estimate(model, settings=settings).material_g > 0
    settings.transform_options = None

    options.bed_shape = [(-5, -5), (45, -5), (45, 25), (-5, 25)]
    assert not slicer.validate_build_volume(model, settings=settings).fits
    with pytest.raises(BuildPlateExceededError, match="SLA display"):
        slicer.slice(model, settings=settings)

    options.bed_shape = [(-5, -5), (35, -5), (35, 25), (-5, 25)]
    assert slicer.validate_build_volume(model, settings=settings).fits
    result = slicer.slice(model, settings=settings)
    with ZipFile(result.output_path) as archive:
        images = (name for name in archive.namelist() if name.endswith(".png"))
        assert any(
            Image.open(io.BytesIO(archive.read(name))).getbbox() is not None
            for name in images
        )


@pytest.mark.native_slicer
@pytest.mark.parametrize("pad", [False, True])
def test_sla_supports_must_fit_display(tmp_path: Path, pad: bool) -> None:
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    slicer = PrusaSlicerSLA()
    options = PrintOptions(
        sla_archive_format="SL1",
        bed_shape=[(0, 0), (10, 0), (10, 10), (0, 10)],
        display_width=10,
        display_height=10,
        display_pixels_x=200,
        display_pixels_y=200,
        layer_height=0.1,
        initial_layer_height=0.1,
        supports_enable=True,
        pad_enable=pad,
    )
    settings = PSSLASliceSettings(output=tmp_path, options=options)
    assert slicer.validate_build_volume(model, settings=settings).fits
    with pytest.raises(BuildPlateExceededError, match="Supports or pad"):
        slicer.estimate(model, settings=settings)
    with pytest.raises(BuildPlateExceededError, match="Supports or pad"):
        slicer.slice(model, settings=settings)
    assert not list(tmp_path.glob("*.sl1"))

    options.bed_shape = [(0, 0), (20, 0), (20, 20), (0, 20)]
    options.display_width = options.display_height = 20
    estimate = slicer.estimate(model, settings=settings)
    result = slicer.slice(model, settings=settings)
    assert result.estimate.support_material_ml == pytest.approx(
        estimate.support_material_ml
    )
    assert estimate.support_material_g > 0
    with ZipFile(result.output_path) as archive:
        layers = [
            Image.open(io.BytesIO(archive.read(name)))
            for name in archive.namelist()
            if name.endswith(".png")
        ]
        assert layers
        for image in layers:
            bounds = image.getbbox()
            if bounds is not None:
                assert 0 < bounds[0] < bounds[2] < image.width
                assert 0 < bounds[1] < bounds[3] < image.height

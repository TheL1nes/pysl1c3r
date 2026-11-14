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

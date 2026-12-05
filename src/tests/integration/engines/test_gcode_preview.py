import struct
import zlib
from pathlib import Path

import pytest
from pydantic import ValidationError

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.utils.gcode import render_gcode_layer
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def test_preview_colors_and_layer_bounds(tmp_path: Path):
    # given
    file = tmp_path / "model.gcode"
    file.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1\nG1 X11 Y12 E1\nG1 X1 Y12\n"
    )
    original = file.read_bytes()

    # when
    image = render_gcode_layer(file, layer=0, width=96, height=64)

    # then
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack_from(">II", image, 16) == (96, 64)
    offset = 8
    compressed = bytearray()
    while offset < len(image):
        length = int.from_bytes(image[offset : offset + 4], "big")
        if image[offset + 4 : offset + 8] == b"IDAT":
            compressed.extend(image[offset + 8 : offset + 8 + length])
        offset += length + 12
    pixels = zlib.decompress(compressed)
    row_size = 1 + 96 * 4
    colors = {
        pixels[y * row_size + 1 + x * 4 : y * row_size + 5 + x * 4]
        for y in range(64)
        for x in range(96)
    }
    assert bytes((190, 190, 190, 255)) in colors
    assert (
        len(colors - {bytes((255, 255, 255, 255)), bytes((190, 190, 190, 255))})
        >= 2
    )
    assert file.read_bytes() == original
    with pytest.raises(ValueError, match="no printable or travel moves"):
        render_gcode_layer(file, layer=5)
    with pytest.raises(ValidationError):
        render_gcode_layer(file, layer=-1)
    file.write_text("G90\nM83\nG1 Z0.2\nG1 X1 Y2 E1\nG1 Z0.4\nG1 X11 Y2 E1\n")
    with pytest.raises(ValueError, match="no recognized layer markers"):
        render_gcode_layer(file, layer=0)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_preview_gcode_from_slicers(
    engine_type: type[PrusaSlicer] | type[OrcaSlicer], tmp_path: Path
):
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    engine = engine_type()
    settings = (
        PSFDMSliceSettings(output=tmp_path)
        if isinstance(engine, PrusaSlicer)
        else OrcaSlicerBBLSliceSettings(outputdir=tmp_path)
    )

    # when
    if isinstance(engine, PrusaSlicer):
        assert isinstance(settings, PSFDMSliceSettings)
        result = engine.slice(model, settings=settings)
    else:
        assert isinstance(settings, OrcaSlicerBBLSliceSettings)
        result = engine.slice(model, settings=settings)
    first = render_gcode_layer(result.output_path, layer=0)
    second = render_gcode_layer(result.output_path, layer=1)

    # then
    assert first.startswith(b"\x89PNG\r\n\x1a\n")
    assert second.startswith(b"\x89PNG\r\n\x1a\n")
    assert first != second

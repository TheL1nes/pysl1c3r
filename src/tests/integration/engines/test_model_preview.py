import struct
import zlib
from pathlib import Path

import pytest
from pydantic import ValidationError

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.model_preview import ModelPreviewSettings
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.preview import read_3mf_preview

__all__: list[str] = []

MODELS = Path(__file__).parents[2] / "test_data" / "models"


def png_pixels(data: bytes) -> bytes:
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    offset = 8
    compressed = bytearray()
    kind = b""
    while offset < len(data):
        length = int.from_bytes(data[offset : offset + 4], "big")
        kind = data[offset + 4 : offset + 8]
        content = data[offset + 8 : offset + 8 + length]
        assert zlib.crc32(kind + content) == int.from_bytes(
            data[offset + 8 + length : offset + 12 + length], "big"
        )
        if kind == b"IDAT":
            compressed.extend(content)
        offset += length + 12
    assert kind == b"IEND"
    return zlib.decompress(compressed)


@pytest.mark.native_slicer
def test_render_model_png_and_preserve_original():
    # given
    file = MODELS / "box.step"
    original = file.read_bytes()
    settings = ModelPreviewSettings(
        width=200,
        height=100,
        view="top",
        model_color=(255, 0, 0),
        background=(1, 2, 3, 0),
    )

    # when
    preview = OrcaSlicer().preview_model(file, settings=settings)

    # then
    assert preview.source == "generated"
    assert preview.material_colors == "not_rendered"
    assert preview.format == "PNG"
    assert (preview.width, preview.height, preview.view) == (200, 100, "top")
    assert struct.unpack_from(">II", preview.data, 16) == (200, 100)
    pixels = png_pixels(preview.data)
    row_size = 1 + 200 * 4
    assert pixels[0] == pixels[50 * row_size] == 0
    assert pixels[1:5] == bytes((1, 2, 3, 0))
    center = 50 * row_size + 1 + 100 * 4
    assert pixels[center : center + 4] == bytes((225, 0, 0, 255))
    assert file.read_bytes() == original


@pytest.mark.native_slicer
def test_embedded_and_generated_previews_are_distinct():
    # given
    file = MODELS / "three_mf" / "prusa-fdm-roundtrip.3mf"
    project = inspect_3mf_structure(file)
    assert project.previews

    # when
    embedded = read_3mf_preview(project, project.previews[0])
    generated = OrcaSlicer().preview_model(file)

    # then
    assert generated.source == "generated"
    assert png_pixels(generated.data)
    assert generated.data != embedded


def test_preview_dimensions_are_bounded():
    # when / then
    with pytest.raises(ValidationError):
        ModelPreviewSettings(width=4097)
    with pytest.raises(ValidationError):
        ModelPreviewSettings(model_color=(256, 0, 0))

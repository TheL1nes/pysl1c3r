import struct
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine import DragonfruitSlicer
from slicer_engine.core import LayerPreviewError, UnsupportedLayerPreviewError
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    SliceJob,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "output_format", [".ctb", ".goo", ".azf", ".nanodlp", ".lumen"]
)
def test_archive_layer_ranges(tmp_path: Path, output_format: str):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    engine = DragonfruitSlicer()
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        job=SliceJob(
            output_format=output_format,
            layer_height_mm=0.5,
            source_width_px=32,
            source_height_px=32,
            width_px=32,
            height_px=32,
            build_width_mm=20,
            build_depth_mm=20,
        ),
    )
    result = engine.slice(model, settings=settings)
    archive = result.output_path
    original = archive.read_bytes()
    last = result.estimate.layers
    selected = range(1, last + 1, 3)
    previews = engine.preview_layers(archive, selected)
    assert list(previews) == list(selected)
    assert engine.preview_layers(archive, range(2, 2)) == {}
    first = engine.preview_layers(archive, range(1, 2))[1]
    final = engine.preview_layers(archive, range(last, last + 1))[last]
    assert first == previews[1]
    assert first != final
    for image in (first, final, *previews.values()):
        assert image.startswith(b"\x89PNG\r\n\x1a\n")
        assert struct.unpack(">II", image[16:24]) == (32, 32)
    reverse = range(last, 0, -3)
    assert list(engine.preview_layers(archive, reverse)) == list(reverse)
    with pytest.raises(ValueError, match="start at one"):
        engine.preview_layers(archive, range(0, 1))
    with pytest.raises(LayerPreviewError):
        engine.preview_layers(archive, range(last + 1, last + 2))
    if output_format == ".nanodlp":
        with ZipFile(archive) as source:
            assert first == source.read("1.png")
            assert final == source.read(f"{last}.png")
    assert archive.read_bytes() == original


@pytest.mark.native_slicer
def test_unsupported_archive_preview(tmp_path: Path):
    archive = tmp_path / "file.aff"
    archive.touch()
    with pytest.raises(UnsupportedLayerPreviewError) as error:
        DragonfruitSlicer().preview_layers(archive, range(1, 2))
    assert isinstance(error.value, LayerPreviewError)
    assert error.value.__cause__ is not None

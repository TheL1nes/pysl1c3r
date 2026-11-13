import struct
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from slicer_engine import DragonfruitSlicer
from slicer_engine.core import LayerPreviewError
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    SliceJob,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "output_format", [".ctb", ".aff", ".azf", ".goo", ".lumen", ".nanodlp"]
)
def test_dragonfruit_layer_preview_ranges(tmp_path: Path, output_format: str):
    model = tmp_path / "stepped.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((-2, -2, 0), (2, 2, 1))
        + box_triangles((-4, -4, 1), (4, 4, 2))
    )
    engine = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(
            auto_supports=False, layer_height_mm=0.25
        )
    )
    result = engine.slice(
        model,
        settings=DragonfruitSliceSettings(
            output=tmp_path,
            job=SliceJob(
                output_format=output_format,
                source_width_px=128,
                source_height_px=128,
                width_px=128,
                height_px=128,
                build_width_mm=20,
                build_depth_mm=20,
            ),
        ),
    )
    last = result.estimate.layers
    if output_format == ".aff":
        with pytest.raises(LayerPreviewError, match="does not implement"):
            engine.preview_layers(result.output_path, range(1, 2))
        return
    images = engine.preview_layers(result.output_path, range(1, last + 1))
    assert list(images) == list(range(1, last + 1))
    first_image = Image.open(BytesIO(images[1]))
    last_image = Image.open(BytesIO(images[last]))
    assert first_image.format == last_image.format == "PNG"
    first_bounds = first_image.getbbox()
    last_bounds = last_image.getbbox()
    assert first_bounds is not None and last_bounds is not None
    assert last_bounds[2] - last_bounds[0] > first_bounds[2] - first_bounds[0]
    assert engine.preview_layers(result.output_path, range(last, 0, -2)) == {
        layer: images[layer] for layer in range(last, 0, -2)
    }
    assert engine.preview_layers(result.output_path, range(1, 1)) == {}
    with pytest.raises(ValueError, match="start at one"):
        engine.preview_layers(result.output_path, range(0, 1))
    with pytest.raises(LayerPreviewError):
        engine.preview_layers(result.output_path, range(last + 1, last + 2))

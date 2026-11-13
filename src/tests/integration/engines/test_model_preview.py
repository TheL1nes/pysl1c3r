import struct
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.model_preview import ModelPreviewSettings
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

MODELS = Path(__file__).parents[2] / "test_data" / "models"


@pytest.mark.native_slicer
def test_render_model_preview_without_slicing(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((2, 3, 4), (22, 13, 9))
    )
    original = file.read_bytes()
    settings = ModelPreviewSettings(
        width=200, height=100, view="top", background=(1, 2, 3, 0)
    )
    result = OrcaSlicer().preview_model(file, settings=settings)
    assert result.source == "generated"
    assert result.material_colors == "not_rendered"
    assert result.format == "PNG"
    assert (result.width, result.height, result.view) == (200, 100, "top")
    image = Image.open(BytesIO(result.data))
    assert image.format == "PNG" and image.mode == "RGBA"
    assert image.size == (200, 100)
    assert image.getpixel((0, 0)) == (1, 2, 3, 0)
    bounds = image.getchannel("A").getbbox()
    assert bounds is not None
    assert (bounds[2] - bounds[0]) / (bounds[3] - bounds[1]) == pytest.approx(
        2, abs=0.05
    )
    assert file.read_bytes() == original
    assert list(tmp_path.iterdir()) == [file]
    assert (
        OrcaSlicer().preview_model(file, settings=settings).data == result.data
    )
    settings.view = "isometric"
    assert (
        OrcaSlicer().preview_model(file, settings=settings).data != result.data
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "file",
    [MODELS / "box.step", MODELS / "three_mf" / "prusa-fdm-roundtrip.3mf"],
)
def test_render_real_step_and_project(file: Path):
    original = file.read_bytes()
    preview = OrcaSlicer().preview_model(file)
    image = Image.open(BytesIO(preview.data))
    assert image.size == (512, 512)
    assert image.getpixel((0, 0)) == (255, 255, 255, 255)
    assert image.getbbox() == (0, 0, 512, 512)
    assert len(image.getcolors(maxcolors=1000) or []) > 1
    assert file.read_bytes() == original


@pytest.mark.native_slicer
def test_render_real_bambu_project_plate():
    file = MODELS / "three_mf" / "bambu-auto-pa-line-dual.3mf"
    before = file.read_bytes()
    engine = OrcaSlicer()
    result = engine.preview_model(
        file, settings=ModelPreviewSettings(plate_id=1)
    )
    assert result.plate_id == 1
    assert result.data == engine.preview_model(file).data
    assert file.read_bytes() == before


@pytest.mark.native_slicer
def test_render_obj(tmp_path: Path):
    file = tmp_path / "triangle.obj"
    file.write_text(
        "v 0 0 0\nv 10 0 0\nv 0 10 0\nv 0 0 10\n"
        "f 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n"
    )
    result = OrcaSlicer().preview_model(
        file, settings=ModelPreviewSettings(view="top")
    )
    image = Image.open(BytesIO(result.data))
    assert len(image.getcolors(maxcolors=1000) or []) > 1


@pytest.mark.native_slicer
def test_preview_accepts_open_surfaces_and_small_models(tmp_path: Path):
    surface = tmp_path / "surface.obj"
    surface.write_text("v 0 0 0\nv 10 0 0\nv 0 10 0\nf 1 2 3\n")
    small = tmp_path / "small.stl"
    small.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (0.1, 0.1, 0.1))
    )
    engine = OrcaSlicer()
    for file in (surface, small):
        before = file.read_bytes()
        result = engine.preview_model(
            file, settings=ModelPreviewSettings(view="top")
        )
        image = Image.open(BytesIO(result.data))
        assert len(image.getcolors(maxcolors=1000) or []) > 1
        assert file.read_bytes() == before


@pytest.mark.native_slicer
def test_top_preview_hides_geometry_behind_nearer_faces(tmp_path: Path):
    near = tmp_path / "near.obj"
    combined = tmp_path / "combined.obj"
    near.write_text(
        "v 0 0 0\nv 10 0 0\nv 0 10 0\nv 0 0 10\n"
        "f 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n"
    )
    combined.write_text(
        near.read_text() + "v 0 0 -20\nv 10 0 -20\nv 0 10 -20\nv 0 0 -30\n"
        "f 5 6 7\nf 5 8 6\nf 6 8 7\nf 7 8 5\n"
    )
    settings = ModelPreviewSettings(view="top", background=(255, 255, 255, 0))
    engine = OrcaSlicer()
    assert (
        engine.preview_model(near, settings=settings).data
        == engine.preview_model(combined, settings=settings).data
    )

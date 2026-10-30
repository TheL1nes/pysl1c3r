import json
import os
import struct
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine import DragonfruitSlicer
from slicer_engine.core import DragonfruitSlicerError
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from slicer_engine.utils import get_dragonfruit_slicer
from tests.fixtures.meshes import box_triangles

pytestmark = pytest.mark.dragonfruit


@pytest.fixture(scope="module")
def native_slicer() -> DragonfruitSlicer:
    if configured_path := os.environ.get("DRAGONFRUIT_CLI"):
        binary = Path(configured_path)
        assert binary.is_file(), f"DRAGONFRUIT_CLI does not exist: {binary}"
    else:
        try:
            binary = get_dragonfruit_slicer()
        except FileNotFoundError:
            pytest.skip(
                "Install the bundled DragonFruit AppImage or configure DRAGONFRUIT_CLI"
            )
    return DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(slicer_path=binary)
    )


@pytest.fixture
def box_mesh(tmp_path: Path) -> Path:
    path = tmp_path / "box with spaces.stl"
    path.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-2, 0, 0), (0, 1, 0.8))
    )
    return path


@pytest.fixture
def native_settings(tmp_path: Path) -> DragonfruitSliceSettings:
    return DragonfruitSliceSettings(
        output=tmp_path / "box.nanodlp",
        layer_height=0.2,
        build_width_mm=8,
        build_depth_mm=8,
        source_width_px=64,
        source_height_px=64,
        png_compression="fastest",
    )


def _png_pixels(png: bytes) -> list[list[int]]:
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, height, bit_depth, color, _, _, interlace = struct.unpack(
        ">IIBBBBB", png[16:29]
    )
    assert (width, height, color, interlace) == (64, 64, 0, 0)
    assert bit_depth in (1, 8)
    compressed = bytearray()
    offset = 8
    while offset < len(png):
        length = struct.unpack(">I", png[offset : offset + 4])[0]
        kind = png[offset + 4 : offset + 8]
        data = png[offset + 8 : offset + 8 + length]
        if kind == b"IDAT":
            compressed.extend(data)
        offset += length + 12
    scanlines = zlib.decompress(compressed)
    stride = (width * bit_depth + 7) // 8
    assert len(scanlines) == (stride + 1) * height
    pixels = []
    for start in range(0, len(scanlines), stride + 1):
        # The fastest compression preset writes unfiltered scanlines.
        assert scanlines[start] == 0
        row = scanlines[start + 1 : start + stride + 1]
        pixels.append(
            list(row)
            if bit_depth == 8
            else [
                255 if row[x // 8] & (128 >> (x % 8)) else 0
                for x in range(width)
            ]
        )
    return pixels


async def test_native_mesh_info(
    native_slicer: DragonfruitSlicer, box_mesh: Path
):
    (info,) = await native_slicer.info(box_mesh)
    assert info.volume == pytest.approx(1.6)
    assert info.number_of_facets == 12
    assert (info.size_x, info.size_y, info.size_z) == pytest.approx((2, 1, 0.8))
    assert (info.min_x, info.max_x) == (-2, 0)


@pytest.mark.parametrize("anti_aliasing", ["Off", "4x"])
async def test_native_slice_contains_model(
    native_slicer: DragonfruitSlicer,
    box_mesh: Path,
    native_settings: DragonfruitSliceSettings,
    anti_aliasing: str,
):
    settings = DragonfruitSliceSettings.model_validate(
        {
            **native_settings.model_dump(exclude_none=True),
            "anti_aliasing": anti_aliasing,
        }
    )
    result = await native_slicer.slice(box_mesh, settings=settings)
    assert result.layers == 4
    assert result.slice_time.total_seconds() > 0
    with ZipFile(result.output_file) as archive:
        assert archive.testzip() is None
        layer_names = {
            name
            for name in archive.namelist()
            if name.removesuffix(".png").isdigit()
        }
        assert layer_names == {"1.png", "2.png", "3.png", "4.png"}
        for name in layer_names:
            pixels = _png_pixels(archive.read(name))
            assert any(value for row in pixels for value in row)
            assert any(value == 0 for row in pixels for value in row)
    preview = await native_slicer.preview_layer(
        result.output_file,
        layer=1,
        output_file_path=result.output_file.with_suffix(".png"),
    )
    with ZipFile(result.output_file) as archive:
        assert preview.read_bytes() == archive.read("1.png")
    previews = await native_slicer.preview_layers(
        result.output_file,
        layers=range(1, result.layers + 1),
        output_directory=result.output_file.parent,
    )
    with ZipFile(result.output_file) as archive:
        assert [path.name for path in previews] == [
            "1.png",
            "2.png",
            "3.png",
            "4.png",
        ]
        for path in previews:
            assert path.read_bytes() == archive.read(path.name)


@pytest.mark.parametrize(
    ("minimum_z", "raw_positions"), [(5.0, False), (-5.0, True)]
)
async def test_native_rejects_nonzero_z_without_job(
    native_slicer: DragonfruitSlicer,
    box_mesh: Path,
    native_settings: DragonfruitSliceSettings,
    minimum_z: float,
    raw_positions: bool,
):
    data = (
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-2, 0, minimum_z), (0, 1, minimum_z + 1))
    )
    box_mesh.write_bytes(data)
    source = box_mesh
    if raw_positions:
        source = box_mesh.parent / "positions.bin"
        source.write_bytes(
            b"".join(
                data[start + 12 : start + 48]
                for start in range(84, len(data), 50)
            )
        )
    original = source.read_bytes()
    settings = native_settings.model_copy(update={"layer_height": 0.25})
    with pytest.raises(ValueError, match=r"min_z.*job"):
        await native_slicer.slice(source, settings=settings)
    assert source.read_bytes() == original
    assert settings.output is not None
    assert not settings.output.exists()


async def test_native_elevated_mesh_with_explicit_job(
    native_slicer: DragonfruitSlicer, box_mesh: Path, tmp_path: Path
):
    box_mesh.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((-2, 0, 5), (0, 1, 6))
    )
    job = tmp_path / "elevated-job.json"
    job.write_text(
        json.dumps(
            {
                "output_format": ".nanodlp",
                "source_width_px": 64,
                "source_height_px": 64,
                "width_px": 64,
                "height_px": 64,
                "build_width_mm": 8,
                "build_depth_mm": 8,
                "layer_height_mm": 0.25,
                "total_layers": 24,
                "png_compression_strategy": "fastest",
                "metadata_json": "{}",
            }
        )
    )
    result = await native_slicer.slice(
        box_mesh,
        settings=DragonfruitSliceSettings(
            job=job, output=tmp_path / "elevated.nanodlp"
        ),
    )
    assert result.layers == 24
    with ZipFile(result.output_file) as archive:
        assert not any(
            value for row in _png_pixels(archive.read("1.png")) for value in row
        )
        assert any(
            value
            for row in _png_pixels(archive.read("24.png"))
            for value in row
        )


@pytest.mark.parametrize("raw_positions", [False, True])
async def test_native_export_3mf(
    native_slicer: DragonfruitSlicer,
    box_mesh: Path,
    tmp_path: Path,
    raw_positions: bool,
):
    if raw_positions:
        data = box_mesh.read_bytes()
        box_mesh = tmp_path / "renamed geometry.BIN"
        box_mesh.write_bytes(
            b"".join(
                data[start + 12 : start + 48]
                for start in range(84, len(data), 50)
            )
        )
    original = box_mesh.read_bytes()
    (info,) = await native_slicer.info(box_mesh)
    assert info.filename == box_mesh.name
    assert info.volume == pytest.approx(1.6)
    project = await native_slicer.export_project(
        box_mesh, output_file_path=tmp_path / "box.3mf"
    )
    with ZipFile(project) as archive:
        assert archive.testzip() is None
        document = ET.fromstring(archive.read("3D/3dmodel.model"))
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    assert len(document.findall(".//m:triangle", ns)) == 12
    assert box_mesh.read_bytes() == original


async def test_native_invalid_mesh_raises_error(
    native_slicer: DragonfruitSlicer,
    tmp_path: Path,
):
    broken = tmp_path / "broken.stl"
    broken.write_bytes(b"invalid STL")
    with pytest.raises(DragonfruitSlicerError, match="STL") as error:
        await native_slicer.slice(
            broken,
            settings=DragonfruitSliceSettings(
                output=tmp_path / "broken.nanodlp"
            ),
        )
    assert error.value.status_code != 0

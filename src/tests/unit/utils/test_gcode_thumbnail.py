import base64
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from slicer_engine.utils.gcode_thumbnail import read_gcode_thumbnails

__all__: list[str] = []


def thumbnail_block(image_format: str, tag: str) -> tuple[str, bytes]:
    output = BytesIO()
    Image.new("RGB", (4, 3), (10, 20, 30)).save(output, format=image_format)
    data = output.getvalue()
    encoded = base64.b64encode(data).decode("ascii")
    lines = "\n".join(
        f"; {encoded[i : i + 78]}" for i in range(0, len(encoded), 78)
    )
    return f"; {tag} begin 4x3 {len(encoded)}\n{lines}\n; {tag} end\n", data


@pytest.mark.parametrize(
    ("image_format", "tag"),
    [("PNG", "thumbnail"), ("JPEG", "thumbnail_JPG"), ("QOI", "thumbnail_QOI")],
)
def test_reads_embedded_thumbnails(tmp_path: Path, image_format: str, tag: str):
    block, image = thumbnail_block(image_format, tag)
    path = tmp_path / "model.gcode"
    path.write_text(f"G90\n{block}G1 X1 Y2\n{block}")
    before = path.read_bytes()
    previews = read_gcode_thumbnails(path)
    assert len(previews) == 2
    assert all(preview.source == "embedded" for preview in previews)
    assert all(preview.format == image_format for preview in previews)
    assert all(
        (preview.width, preview.height) == (4, 3) for preview in previews
    )
    assert all(preview.data == image for preview in previews)
    assert path.read_bytes() == before


def test_no_embedded_thumbnail_is_not_an_error(tmp_path: Path):
    path = tmp_path / "empty.gcode"
    path.write_text("G90\nG1 X1 Y2\n")
    assert read_gcode_thumbnails(path) == []


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("; thumbnail_BIQU begin 4x3 4\n", "Unsupported"),
        ("; thumbnail begin 0x3 4\n", "dimensions"),
        ("; thumbnail begin 4097x3 4\n", "dimensions"),
        ("; thumbnail begin 4x3 16777217\n", "size limit"),
        ("; thumbnail begin 4x3 4\n; AAAA\n", "Incomplete"),
        ("; thumbnail begin 4x3 4\nG1 X1\n", "Invalid G-code thumbnail data"),
        ("; thumbnail begin 4x3 4\n; AAAAA\n", "size does not match"),
        (
            "; thumbnail begin 4x3 4\n; AAA\n; thumbnail end\n",
            "size does not match",
        ),
        (
            "; thumbnail begin 4x3 4\n; !!!!\n; thumbnail end\n",
            "Invalid G-code thumbnail image",
        ),
        (
            "; thumbnail begin 4x3 4\n; AAAA\n; thumbnail end\n",
            "Invalid G-code thumbnail image",
        ),
    ],
)
def test_rejects_invalid_thumbnails(tmp_path: Path, content: str, message: str):
    path = tmp_path / "invalid.gcode"
    path.write_text(content)
    with pytest.raises(ValueError, match=message):
        read_gcode_thumbnails(path)


def test_rejects_image_with_incorrect_declared_dimensions(tmp_path: Path):
    block, _ = thumbnail_block("PNG", "thumbnail")
    path = tmp_path / "invalid.gcode"
    path.write_text(block.replace("4x3", "5x3"))
    with pytest.raises(ValueError, match="does not match header"):
        read_gcode_thumbnails(path)


def test_rejects_thumbnail_total_over_limit(tmp_path: Path, monkeypatch):
    block, _ = thumbnail_block("PNG", "thumbnail")
    path = tmp_path / "large.gcode"
    path.write_text(block * 2)
    size = int(block.splitlines()[0].split()[-1])
    monkeypatch.setattr(
        "slicer_engine.utils.gcode_thumbnail.MAX_TOTAL_ENCODED_SIZE", size
    )
    with pytest.raises(ValueError, match="size limit"):
        read_gcode_thumbnails(path)


def test_rejects_thumbnail_with_incorrect_format(tmp_path: Path):
    block, _ = thumbnail_block("JPEG", "thumbnail")
    path = tmp_path / "invalid.gcode"
    path.write_text(block)
    with pytest.raises(ValueError, match="does not match header"):
        read_gcode_thumbnails(path)

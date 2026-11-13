import base64
import binascii
import re
from io import BytesIO
from typing import Literal, TextIO

from PIL import Image
from pydantic import FilePath, validate_call

from slicer_engine.schemas.engines.gcode import GCodeThumbnail

__all__ = ["read_gcode_thumbnails"]

THUMBNAIL_BEGIN = re.compile(
    r";\s*(thumbnail(?:_[A-Za-z0-9]+)?)\s+begin\s+(\d+)x(\d+)\s+(\d+)\s*"
)
THUMBNAIL_FORMATS: dict[str, Literal["PNG", "JPEG", "QOI"]] = {
    "thumbnail": "PNG",
    "thumbnail_JPG": "JPEG",
    "thumbnail_QOI": "QOI",
}
MAX_ENCODED_SIZE = 16 * 1024 * 1024
MAX_TOTAL_ENCODED_SIZE = 64 * 1024 * 1024
MAX_DIMENSION = 4096


def read_thumbnail_data(stream: TextIO, tag: str, size: int) -> bytes:
    chunks: list[str] = []
    encoded_size = 0
    for line in stream:
        line = line.strip()
        if line == f"; {tag} end":
            break
        if not line.startswith(";"):
            raise ValueError("Invalid G-code thumbnail data")
        chunk = line[1:].strip()
        if chunk:
            chunks.append(chunk)
        encoded_size += len(chunk)
        if encoded_size > size:
            raise ValueError("G-code thumbnail size does not match header")
    else:
        raise ValueError("Incomplete G-code thumbnail")
    if encoded_size != size:
        raise ValueError("G-code thumbnail size does not match header")
    try:
        return base64.b64decode("".join(chunks), validate=True)
    except binascii.Error as error:
        raise ValueError("Invalid G-code thumbnail image") from error


@validate_call
def read_gcode_thumbnails(file: FilePath) -> list[GCodeThumbnail]:
    thumbnails: list[GCodeThumbnail] = []
    total = 0
    with file.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            match = THUMBNAIL_BEGIN.fullmatch(line.strip())
            if match is None:
                continue
            tag, width_text, height_text, size_text = match.groups()
            image_format = THUMBNAIL_FORMATS.get(tag)
            if image_format is None:
                raise ValueError(f"Unsupported G-code thumbnail format: {tag}")
            width, height, size = (
                int(width_text),
                int(height_text),
                int(size_text),
            )
            if not (0 < width <= MAX_DIMENSION and 0 < height <= MAX_DIMENSION):
                raise ValueError("Invalid G-code thumbnail dimensions")
            total += size
            if (
                size <= 0
                or size > MAX_ENCODED_SIZE
                or total > MAX_TOTAL_ENCODED_SIZE
            ):
                raise ValueError("G-code thumbnail exceeds size limit")
            data = read_thumbnail_data(stream, tag, size)
            try:
                with Image.open(BytesIO(data)) as image:
                    if image.format != image_format or image.size != (
                        width,
                        height,
                    ):
                        raise ValueError(
                            "G-code thumbnail does not match header"
                        )
                    image.load()
            except (OSError, Image.DecompressionBombError) as error:
                raise ValueError("Invalid G-code thumbnail image") from error
            thumbnails.append(
                GCodeThumbnail(
                    format=image_format, width=width, height=height, data=data
                )
            )
    return thumbnails

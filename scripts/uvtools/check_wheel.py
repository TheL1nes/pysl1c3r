import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from slicer_engine.engines.uvtools import (
    InvalidArchiveError,
    UnsupportedArchiveError,
    metadata,
    preview_layers,
    thumbnails,
)
from slicer_engine.schemas.engines.uvtools import (
    ArchiveMetadata,
    ArchiveThumbnail,
)

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("archive", type=Path)
parser.add_argument("ctb", type=Path)
args = parser.parse_args()
original = args.archive.read_bytes()
ctb_original = args.ctb.read_bytes()
info = metadata(args.archive, full=True)
assert isinstance(info, ArchiveMetadata)
assert info.layers == 45 and info.seconds > 0
assert info.image_volume_ml is not None and info.image_volume_ml > 0
images = preview_layers(args.archive, first=0, end=2)
assert len(images) == 2 and all(
    image.startswith(b"\x89PNG\r\n\x1a\n") for image in images
)
assert preview_layers(args.archive, first=45, end=45) == []
try:
    preview_layers(args.archive, first=-1, end=1)
except ValidationError:
    pass
else:
    raise AssertionError("Negative layer was accepted")
try:
    preview_layers(args.archive, first=44, end=46)
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range layer was accepted")
for image in thumbnails(args.archive):
    assert isinstance(image, ArchiveThumbnail)
    assert image.source == "unknown" and image.data.startswith(
        b"\x89PNG\r\n\x1a\n"
    )
assert metadata(args.ctb).layers == 80
assert preview_layers(args.ctb, first=79, end=80)[0].startswith(
    b"\x89PNG\r\n\x1a\n"
)
ctb_thumbnails = thumbnails(args.ctb)
assert ctb_thumbnails
assert all(
    image.source == "unknown" and image.data.startswith(b"\x89PNG\r\n\x1a\n")
    for image in ctb_thumbnails
)
assert args.archive.read_bytes() == original
assert args.ctb.read_bytes() == ctb_original
with TemporaryDirectory() as directory:
    invalid = Path(directory) / "invalid.sl1"
    invalid.write_bytes(b"invalid")
    try:
        metadata(invalid)
    except InvalidArchiveError:
        pass
    else:
        raise AssertionError("Invalid archive was accepted")
    unsupported = Path(directory) / "unsupported.xyz"
    unsupported.write_bytes(b"invalid")
    try:
        metadata(unsupported)
    except UnsupportedArchiveError:
        pass
    else:
        raise AssertionError("Unsupported archive was accepted")
sys.stdout.write(
    "Installed UVTools API read SL1 and CTB metadata and previews\n"
)

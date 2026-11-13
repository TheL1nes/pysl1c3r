import argparse
import struct
import sys
from pathlib import Path

import uvtools_probe

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("runtime_config", type=Path)
parser.add_argument("assembly", type=Path)
parser.add_argument("dotnet_root", type=Path)
parser.add_argument("archive", type=Path)
parser.add_argument("expected_layers", type=int)
args = parser.parse_args()

paths = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
    str(args.archive.resolve(strict=True)),
)
partial = uvtools_probe.metadata(*paths)
full = uvtools_probe.metadata(*paths, full=True)
assert partial.layers == full.layers == args.expected_layers
assert partial.image_volume_ml is None
assert partial.seconds == full.seconds
images = uvtools_probe.preview_layers(*paths, 0, 2)
assert len(images) == 2
for png in images:
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack_from(">II", png, 16)
    assert width > 0 and height > 0
assert uvtools_probe.preview_layers(*paths, 0, 0) == []
try:
    uvtools_probe.preview_layers(
        *paths, args.expected_layers, args.expected_layers + 1
    )
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range layer was accepted")
sys.stdout.write(
    f"layers={full.layers} seconds={full.seconds} partial_ml={partial.milliliters} full_ml={full.milliliters} image_volume_ml={full.image_volume_ml}\n"
)

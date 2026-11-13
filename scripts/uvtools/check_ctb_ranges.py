import argparse
import hashlib
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uvtools_probe

__all__: list[str] = []

LAYER_TABLE_OFFSET_FIELD = 64
LAYER_DATA_SIZE_FIELD = 16

parser = argparse.ArgumentParser()
parser.add_argument("runtime_config", type=Path)
parser.add_argument("assembly", type=Path)
parser.add_argument("dotnet_root", type=Path)
args = parser.parse_args()
fixture = (
    Path(__file__).resolve().parents[2]
    / "src/tests/test_data/models/sla/cube-80-layers.ctb"
)
original = fixture.read_bytes()
paths = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
    str(fixture),
)
assert uvtools_probe.metadata(*paths).layers == 80
expected = "842ee05997665268ba98a29444a25c9a41adfbfafeb8243ee77bfeb4af6f2753"
for start, end in ((0, 1), (39, 42), (79, 80)):
    images = uvtools_probe.preview_layers(*paths, start, end)
    assert len(images) == end - start
    assert all(
        hashlib.sha256(image).hexdigest() == expected for image in images
    )
assert uvtools_probe.preview_layers(*paths, 80, 80) == []
try:
    uvtools_probe.preview_layers(*paths, 81, 81)
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range empty range was accepted")
assert fixture.read_bytes() == original
with TemporaryDirectory() as directory:
    damaged = Path(directory) / "damaged.ctb"
    content = bytearray(original)
    table_offset = struct.unpack_from("<I", content, LAYER_TABLE_OFFSET_FIELD)[
        0
    ]
    struct.pack_into(
        "<I", content, table_offset + LAYER_DATA_SIZE_FIELD, len(content) + 1
    )
    damaged.write_bytes(content)
    damaged_paths = (*paths[:3], str(damaged))
    assert (
        hashlib.sha256(
            uvtools_probe.preview_layers(*damaged_paths, 1, 2)[0]
        ).hexdigest()
        == expected
    )
    try:
        uvtools_probe.preview_layers(*damaged_paths, 0, 1)
    except uvtools_probe.InvalidArchiveError:
        pass
    else:
        raise AssertionError("Out-of-bounds CTB layer data was accepted")
    assert damaged.read_bytes() == content
sys.stdout.write("CTB selected layers match UVTools full-decode reference\n")

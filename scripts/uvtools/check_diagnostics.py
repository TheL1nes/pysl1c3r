import argparse
import struct
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import uvtools_probe

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("runtime_config", type=Path)
parser.add_argument("assembly", type=Path)
parser.add_argument("dotnet_root", type=Path)
args = parser.parse_args()
fixture = (
    Path(__file__).resolve().parents[2]
    / "src/tests/test_data/models/sla/prusa-native-estimate.sl1"
)
runtime = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
)
original = fixture.read_bytes()
report = uvtools_probe.diagnostics(*runtime, str(fixture))
assert any(
    issue.type == uvtools_probe.IssueType.ISLAND
    and issue.first_layer == 35
    and issue.last_layer == 35
    for issue in report.issues
)
assert fixture.read_bytes() == original

with TemporaryDirectory() as directory:
    damaged = Path(directory) / "empty-layer.sl1"
    with ZipFile(fixture) as source, ZipFile(damaged, "w") as target:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename.endswith("00022.png"):
                width, height = struct.unpack_from(">II", data, 16)
                header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
                pixels = zlib.compress((b"\0" * (width + 1)) * height)
                data = b"\x89PNG\r\n\x1a\n"
                for name, content in (
                    (b"IHDR", header),
                    (b"IDAT", pixels),
                    (b"IEND", b""),
                ):
                    data += struct.pack(">I", len(content)) + name + content
                    data += struct.pack(">I", zlib.crc32(name + content))
            target.writestr(entry, data)
    damaged_original = damaged.read_bytes()
    report = uvtools_probe.diagnostics(*runtime, str(damaged))
    assert any(
        issue.type == uvtools_probe.IssueType.EMPTY_LAYER
        and issue.first_layer <= 22 <= issue.last_layer
        for issue in report.issues
    )
    assert damaged.read_bytes() == damaged_original
    try:
        uvtools_probe.diagnostics(
            *runtime, str(Path(directory) / "missing.sl1")
        )
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing archive was accepted")
sys.stdout.write(
    "UVTools detected an island and an empty layer without changing inputs\n"
)

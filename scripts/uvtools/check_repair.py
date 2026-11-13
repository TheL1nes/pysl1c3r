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
    output = Path(directory) / "repaired.sl1"
    result = uvtools_probe.remove_empty_layers(
        *runtime, str(damaged), str(output)
    )
    assert result.output == str(output)
    assert (result.layers_before, result.layers_after) == (45, 44)
    assert result.height_after_mm < result.height_before_mm
    assert result.seconds_before >= 0 and result.seconds_after >= 0
    assert damaged.read_bytes() == damaged_original
    assert uvtools_probe.metadata(*runtime, str(output)).layers == 44
    for before, after in ((0, 0), (21, 21), (23, 22), (44, 43)):
        assert uvtools_probe.preview_layers(
            *runtime, str(damaged), before, before + 1
        ) == uvtools_probe.preview_layers(
            *runtime, str(output), after, after + 1
        )
    report = uvtools_probe.diagnostics(*runtime, str(output))
    assert all(
        issue.type != uvtools_probe.IssueType.EMPTY_LAYER
        for issue in report.issues
    )
    output_original = output.read_bytes()
    for destination in (damaged, output):
        try:
            uvtools_probe.remove_empty_layers(
                *runtime, str(damaged), str(destination)
            )
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing destination was accepted")
    assert (
        output.read_bytes() == output_original
        and damaged.read_bytes() == damaged_original
    )
    link = Path(directory) / "link.sl1"
    link.symlink_to(Path(directory) / "absent.sl1")
    try:
        uvtools_probe.remove_empty_layers(*runtime, str(damaged), str(link))
    except FileExistsError:
        pass
    else:
        raise AssertionError("Dangling symlink destination was accepted")
    assert link.is_symlink() and not (Path(directory) / "absent.sl1").exists()
    try:
        uvtools_probe.remove_empty_layers(
            *runtime, str(damaged), str(Path(directory) / "repaired.ctb")
        )
    except uvtools_probe.UnsupportedArchiveError:
        pass
    else:
        raise AssertionError("Output format change was accepted")
    unchanged = Path(directory) / "unchanged.sl1"
    unchanged_result = uvtools_probe.remove_empty_layers(
        *runtime, str(fixture), str(unchanged)
    )
    assert (unchanged_result.layers_before, unchanged_result.layers_after) == (
        45,
        45,
    )
    try:
        uvtools_probe.remove_empty_layers(
            *runtime,
            str(Path(directory) / "missing.sl1"),
            str(Path(directory) / "missing-output.sl1"),
        )
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing source was accepted")
    assert not list(Path(directory).glob(".slicer-uvtools-*"))
assert fixture.read_bytes() == original
sys.stdout.write(
    "UVTools removed one empty layer from a separate SL1 archive\n"
)

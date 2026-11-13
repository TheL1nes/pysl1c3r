import argparse
import hashlib
import sys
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
original = fixture.read_bytes()
paths = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
    str(fixture),
)
expected = {
    0: "fd843f2c1a32a994ad5de5b73c826174da49b23f97a31c26428a56a467543699",
    22: "78e53c065aa3991c2e73b4cb884681e929c632141e6f918b0472b15aaa7bab20",
    44: "a0a7626829a788b98a393883f7c43576846ed9f3323dd8434ad1c549807d64ce",
}
assert uvtools_probe.metadata(*paths).layers == 45
for index, digest in expected.items():
    images = uvtools_probe.preview_layers(*paths, index, index + 1)
    assert len(images) == 1
    assert hashlib.sha256(images[0]).hexdigest() == digest
assert uvtools_probe.preview_layers(*paths, 45, 45) == []
try:
    uvtools_probe.preview_layers(*paths, 46, 46)
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range empty range was accepted")
with TemporaryDirectory() as directory:
    damaged = Path(directory) / "damaged.sl1"
    with ZipFile(fixture) as source, ZipFile(damaged, "w") as target:
        for entry in source.infolist():
            data = (
                b"invalid PNG"
                if entry.filename.endswith("00000.png")
                else source.read(entry)
            )
            target.writestr(entry, data)
    damaged_bytes = damaged.read_bytes()
    damaged_paths = (*paths[:3], str(damaged))
    assert (
        hashlib.sha256(
            uvtools_probe.preview_layers(*damaged_paths, 22, 23)[0]
        ).hexdigest()
        == expected[22]
    )
    try:
        uvtools_probe.preview_layers(*damaged_paths, 0, 1)
    except uvtools_probe.InvalidArchiveError:
        pass
    else:
        raise AssertionError("Damaged SL1 layer was accepted")
    assert damaged.read_bytes() == damaged_bytes
assert fixture.read_bytes() == original
sys.stdout.write("SL1 selected layers match UVTools full-decode reference\n")

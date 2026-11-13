import argparse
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
parser.add_argument("archive", type=Path)
args = parser.parse_args()

with TemporaryDirectory() as directory:
    source = Path(directory) / "zero-pwm.sl1"
    with ZipFile(args.archive) as original, ZipFile(source, "w") as modified:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "prusaslicer.ini":
                data += b"\nprinter_notes = LightPWM_0\\nBottomLightPWM_0\n"
            modified.writestr(entry, data)
    contents = source.read_bytes()
    paths = (
        str(args.runtime_config.resolve(strict=True)),
        str(args.assembly.resolve(strict=True)),
        str(args.dotnet_root.resolve(strict=True)),
        str(source),
    )
    for full in (False, True):
        assert uvtools_probe.metadata(*paths, full=full).layers == 45
        assert source.read_bytes() == contents
    values = {
        uvtools_probe.metadata(*paths, full=True).recalculated_material_ml
        for _ in range(10)
    }
    assert len(values) == 1 and all(
        value is not None and value > 0 for value in values
    )
    assert source.read_bytes() == contents
    assert len(uvtools_probe.preview_layers(*paths, 0, 2)) == 2
    assert source.read_bytes() == contents
    assert uvtools_probe.thumbnails(*paths)
    assert source.read_bytes() == contents
sys.stdout.write("SL1 source preserved after metadata and layer previews\n")

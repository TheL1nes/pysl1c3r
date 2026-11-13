import argparse
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import uvtools_probe

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("runtime_config", type=Path)
parser.add_argument("assembly", type=Path)
parser.add_argument("dotnet_root", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
source = root / "src/tests/test_data/models/sla/prusa-native-estimate.sl1"
original = source.read_bytes()
runtime = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
)
source_paths = (*runtime, str(source))
with TemporaryDirectory() as directory:
    directory_path = Path(directory)
    output = directory_path / "converted.ctb"
    result = uvtools_probe.convert(*source_paths, str(output))
    assert result.output == str(output) and result.layers == 45
    assert result.losses == "unknown"
    assert (
        result.changed_layers,
        result.changed_pixels,
        result.max_difference,
    ) == (
        45,
        1679,
        1,
    )
    assert source.read_bytes() == original and output.is_file()
    converted_paths = (*runtime, str(output))
    assert uvtools_probe.metadata(*converted_paths).layers == 45
    source_images = uvtools_probe.preview_layers(*source_paths, 0, 45)
    output_images = uvtools_probe.preview_layers(*converted_paths, 0, 45)
    assert result.changed_layers == sum(
        before != after
        for before, after in zip(source_images, output_images, strict=True)
    )
    for index in (0, 22, 44):
        before = source_images[index]
        after = output_images[index]
        assert struct.unpack_from(">II", before, 16) == struct.unpack_from(
            ">II", after, 16
        )
        assert before != after
    existing = output.read_bytes()
    for destination in (output, source):
        try:
            uvtools_probe.convert(*source_paths, str(destination))
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing destination was overwritten")
    assert output.read_bytes() == existing and source.read_bytes() == original
    link = directory_path / "link.ctb"
    link.symlink_to(directory_path / "missing.ctb")
    try:
        uvtools_probe.convert(*source_paths, str(link))
    except FileExistsError:
        pass
    else:
        raise AssertionError("Dangling symlink destination was accepted")
    assert link.is_symlink() and not (directory_path / "missing.ctb").exists()
    try:
        uvtools_probe.convert(
            *source_paths, str(directory_path / "unsupported.xyz")
        )
    except uvtools_probe.UnsupportedArchiveError:
        pass
    else:
        raise AssertionError("Unsupported output format was accepted")
    invalid = directory_path / "invalid.sl1"
    invalid.write_bytes(b"invalid")
    invalid_output = directory_path / "invalid.ctb"
    try:
        uvtools_probe.convert(*runtime, str(invalid), str(invalid_output))
    except uvtools_probe.InvalidArchiveError:
        pass
    else:
        raise AssertionError("Invalid source archive was accepted")
    assert not invalid_output.exists()
    try:
        uvtools_probe.convert(
            *runtime, str(directory_path / "missing.sl1"), str(invalid_output)
        )
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing source was accepted")
    try:
        uvtools_probe.convert(
            *source_paths, str(directory_path / "missing" / "converted.ctb")
        )
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing output directory was accepted")
    concurrent = directory_path / "concurrent.ctb"
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(uvtools_probe.convert, *source_paths, str(concurrent))
            for _ in range(2)
        ]
        successes = 0
        failures = 0
        for job in jobs:
            try:
                assert job.result(timeout=60).layers == 45
                successes += 1
            except FileExistsError:
                failures += 1
        assert (successes, failures) == (1, 1)
    assert not list(directory_path.glob(".slicer-uvtools-*"))
sys.stdout.write(
    f"SL1 to CTB conversion: {result.changed_layers} changed layers, "
    f"{result.changed_pixels} changed pixels, "
    f"maximum difference {result.max_difference}/255\n"
)

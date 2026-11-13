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
parser.add_argument("archive", type=Path)
parser.add_argument("expected_layers", type=int)
args = parser.parse_args()

paths = (
    str(args.runtime_config.resolve(strict=True)),
    str(args.assembly.resolve(strict=True)),
    str(args.dotnet_root.resolve(strict=True)),
    str(args.archive.resolve(strict=True)),
)
with TemporaryDirectory() as directory:
    try:
        uvtools_probe.metadata(
            paths[0],
            paths[1],
            str(Path(directory) / "missing-dotnet"),
            paths[3],
        )
    except RuntimeError as error:
        assert str(error) == "hostfxr not found"
    else:
        raise AssertionError("Missing hostfxr was accepted")
partial = uvtools_probe.metadata(*paths)
full = uvtools_probe.metadata(*paths, full=True)
assert partial.layers == full.layers == args.expected_layers
assert partial.image_volume_ml is None
assert partial.recalculated_material_ml is None
assert (full.recalculated_material_ml is None) == (full.image_volume_ml is None)
assert partial.seconds == full.seconds
images = uvtools_probe.preview_layers(*paths, 0, 2)
assert len(images) == 2
for png in images:
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack_from(">II", png, 16)
    assert width > 0 and height > 0
thumbnails = uvtools_probe.thumbnails(*paths)
for thumbnail in thumbnails:
    assert thumbnail.source == "unknown"
    assert thumbnail.processing == "uvtools" and thumbnail.format == "PNG"
    assert thumbnail.data.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack_from(">II", thumbnail.data, 16) == (
        thumbnail.width,
        thumbnail.height,
    )
assert uvtools_probe.preview_layers(*paths, 0, 0) == []
try:
    uvtools_probe.preview_layers(
        *paths, args.expected_layers, args.expected_layers + 1
    )
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range layer was accepted")
with TemporaryDirectory() as directory:
    root = Path(directory)
    missing = root / "missing.sl1"
    unsupported = root / "unsupported.unknown"
    invalid = root / "invalid.sl1"
    directory = root / "directory.sl1"
    unsupported.write_bytes(b"unsupported")
    invalid.write_bytes(b"invalid archive")
    directory.mkdir()
    for file, expected in (
        (missing, FileNotFoundError),
        (unsupported, uvtools_probe.UnsupportedArchiveError),
        (invalid, uvtools_probe.InvalidArchiveError),
        (directory, RuntimeError),
    ):
        error_paths = (*paths[:3], str(file))
        for operation in ("metadata", "preview", "thumbnails"):
            try:
                if operation == "metadata":
                    uvtools_probe.metadata(*error_paths)
                elif operation == "preview":
                    uvtools_probe.preview_layers(*error_paths, 0, 1)
                else:
                    uvtools_probe.thumbnails(*error_paths)
            except expected as error:
                assert str(error)
                if expected is RuntimeError:
                    assert str(error).startswith("UVTools: ")
                    assert len(str(error)) > len("UVTools: ")
            else:
                raise AssertionError(f"{operation} accepted {file}")
assert uvtools_probe.metadata(*paths).layers == args.expected_layers
with ThreadPoolExecutor(max_workers=4) as pool:
    metadata_jobs = [
        pool.submit(uvtools_probe.metadata, *paths, full=True) for _ in range(4)
    ]
    preview_jobs = [
        pool.submit(uvtools_probe.preview_layers, *paths, 0, 2)
        for _ in range(4)
    ]
    thumbnail_jobs = [
        pool.submit(uvtools_probe.thumbnails, *paths) for _ in range(2)
    ]
    missing_job = pool.submit(
        uvtools_probe.metadata, *paths[:3], paths[3] + ".missing"
    )
    for job in metadata_jobs:
        result = job.result(timeout=60)
        assert result.layers == full.layers
        assert result.recalculated_material_ml == full.recalculated_material_ml
    for job in preview_jobs:
        assert job.result(timeout=60) == images
    for job in thumbnail_jobs:
        assert [item.data for item in job.result(timeout=60)] == [
            item.data for item in thumbnails
        ]
    try:
        missing_job.result(timeout=60)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Concurrent missing archive was accepted")
assert uvtools_probe.metadata(*paths).layers == args.expected_layers
sys.stdout.write(
    f"layers={full.layers} seconds={full.seconds} partial_ml={partial.milliliters} full_ml={full.milliliters} image_volume_ml={full.image_volume_ml} recalculated_ml={full.recalculated_material_ml}\n"
)

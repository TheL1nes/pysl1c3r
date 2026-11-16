import lzma
import os
import runpy
import struct
import subprocess
import sys
from pathlib import Path

import pytest

import pysl1c3r
from pysl1c3r import DragonfruitSlicer
from pysl1c3r.engines import uvtools
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    SliceJob,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_uvtools_archive_api(monkeypatch: pytest.MonkeyPatch) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")

    root = Path(__file__).resolve().parents[3]
    if not (root / "scripts/uvtools/check_wheel.py").is_file():
        root = root.parent
    script = root / "scripts/uvtools/check_wheel.py"
    fixtures = Path(__file__).resolve().parents[2] / "test_data/models/sla"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(script),
            str(fixtures / "prusa-native-estimate.sl1"),
            str(fixtures / "cube-80-layers.ctb"),
        ],
    )
    runpy.run_path(str(script), run_name="__main__")


@pytest.mark.native_slicer
@pytest.mark.parametrize("full", [False, True])
def test_uvtools_reads_original_encrypted_ctb_settings(
    tmp_path: Path, full: bool
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    # Dragonfruit 3x3x0.4 mm box, 0.05 mm layers, without supports.
    fixture = (
        Path(__file__).resolve().parents[2]
        / "test_data/models/sla/encrypted-box.ctb.xz"
    )
    original = lzma.decompress(fixture.read_bytes())
    archive = tmp_path / "encrypted-box.ctb"
    archive.write_bytes(original)
    report = uvtools.metadata(archive, full=full)
    assert report.layers == 8
    assert report.stored_seconds == 220
    assert report.stored_milliliters == pytest.approx(0.0036)
    assert archive.read_bytes() == original


@pytest.mark.native_slicer
@pytest.mark.parametrize("auto_supports", [False, True])
@pytest.mark.parametrize("version", ["v3enc", "v4enc", "v5enc"])
def test_encrypted_ctb_preserves_dragonfruit_estimate(
    tmp_path: Path, auto_supports: bool, version: str
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    engine = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(
            auto_supports=auto_supports,
            layer_height_mm=0.05,
            wait_before_exposure_s=0.5,
            wait_after_exposure_s=0.2,
        )
    )
    result = engine.slice(
        model,
        settings=DragonfruitSliceSettings(
            output=tmp_path,
            job=SliceJob(
                format_version=version,
                source_width_px=64,
                source_height_px=64,
                width_px=64,
                height_px=64,
                build_width_mm=20,
                build_depth_mm=20,
            ),
        ),
    )
    if auto_supports:
        assert result.estimate.support_material_ml is not None
        assert result.estimate.support_material_ml > 0
    for full in (False, True):
        report = uvtools.metadata(result.output_path, full=full)
        assert report.layers == result.estimate.layers
        assert report.stored_milliliters == pytest.approx(
            result.estimate.material_ml
        )
        assert report.stored_seconds == pytest.approx(
            result.estimate.estimated_print_time, abs=0.5
        )
        assert report.seconds == pytest.approx(
            result.estimate.estimated_print_time + 300, abs=0.5
        )


@pytest.mark.native_slicer
def test_uvtools_rejects_invalid_encrypted_ctb_settings_size(
    tmp_path: Path,
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    fixture = (
        Path(__file__).resolve().parents[2]
        / "test_data/models/sla/encrypted-box.ctb.xz"
    )
    original = bytearray(lzma.decompress(fixture.read_bytes()))
    struct.pack_into("<I", original, 4, 0xFFFFFFFF)
    archive = tmp_path / "bad-settings.ctb"
    archive.write_bytes(original)
    with pytest.raises(uvtools.InvalidArchiveError, match="settings block"):
        uvtools.metadata(archive)
    assert archive.read_bytes() == original


@pytest.mark.native_slicer
@pytest.mark.skipif(sys.platform != "linux", reason="Linux uses bundled ICU")
@pytest.mark.parametrize("partial", [False, True])
def test_uvtools_missing_icu_does_not_terminate_process(
    tmp_path: Path, partial: bool
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    if partial:
        data = "libicudata.so.72.1.0.3"
        (tmp_path / data).symlink_to(package / "engines/uvtools" / data)

    code = """\
import sys
from pysl1c3r.engines.uvtools import IcuRuntimeError, uvtools_probe

for attempt in range(2):
    try:
        uvtools_probe.metadata(sys.argv[1], '', '', '', False)
    except IcuRuntimeError as error:
        print(error)
    else:
        raise AssertionError('missing ICU was not reported')
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(tmp_path / "Probe.runtimeconfig.json"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.count("libicuuc" if partial else "libicudata") == 2


@pytest.mark.native_slicer
@pytest.mark.skipif(
    sys.platform != "linux", reason="Linux uses bundled OpenSSL"
)
@pytest.mark.parametrize("invalid", [False, True])
def test_uvtools_missing_ssl_does_not_terminate_process(
    tmp_path: Path, invalid: bool
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    runtime = package / "engines/uvtools"
    if not (runtime / "uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    for name in ("data", "uc", "i18n"):
        library = f"libicu{name}.so.72.1.0.3"
        (tmp_path / library).symlink_to(runtime / library)
    if invalid:
        (tmp_path / ".dylibs").mkdir()
        (tmp_path / ".dylibs/libssl.so.3").symlink_to(
            runtime / "uvtools_probe.so"
        )
    code = """\
import sys
from pysl1c3r.engines.uvtools import SslRuntimeError, uvtools_probe

for attempt in range(2):
    try:
        uvtools_probe.metadata(sys.argv[1], '', '', '', False)
    except SslRuntimeError as error:
        print(error)
    else:
        raise AssertionError('missing OpenSSL was not reported')
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(tmp_path / "Probe.runtimeconfig.json"),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    message = "compatible OpenSSL 3" if invalid else "libssl.so.3"
    assert result.stdout.count(message) == 2


@pytest.mark.native_slicer
@pytest.mark.skipif(
    sys.platform != "linux", reason="Linux uses bundled OpenSSL"
)
@pytest.mark.parametrize("ssl_first", [False, True])
def test_uvtools_reads_encrypted_ctb_in_fresh_process(
    tmp_path: Path, ssl_first: bool
) -> None:
    runtime = Path(pysl1c3r.__file__).resolve().parent / "engines/uvtools"
    if not (runtime / "uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (2, 2, 2))
    )
    archive = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(
            auto_supports=False, layer_height_mm=0.25
        )
    ).slice(
        model,
        settings=DragonfruitSliceSettings(
            output=tmp_path,
            job=SliceJob(
                format_version="v5enc",
                source_width_px=128,
                source_height_px=128,
                width_px=128,
                height_px=128,
            ),
        ),
    )
    code = (
        ("import ssl\nssl.create_default_context()\n" if ssl_first else "")
        + """\
import sys
from pathlib import Path
from pysl1c3r.engines.uvtools import metadata

print(metadata(Path(sys.argv[1]), full=True).layers)
"""
    )
    result = subprocess.run(
        [sys.executable, "-c", code, str(archive.output_path)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    assert int(result.stdout.strip()) == archive.estimate.layers


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("same", "45"),
        ("conflict", "different configuration properties"),
        ("invariant", "globalization-invariant mode"),
        ("environment", "globalization-invariant mode"),
        ("env_removed", "globalization-invariant mode"),
        ("env_removed_permissive", "globalization-invariant mode"),
        ("env_added", "45"),
    ],
)
def test_uvtools_with_existing_runtime(
    tmp_path: Path, mode: str, expected: str
) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    runtime = package / "engines/uvtools"
    if not (runtime / "uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    tests = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment.pop("DOTNET_SYSTEM_GLOBALIZATION_INVARIANT", None)
    environment.pop(
        "DOTNET_SYSTEM_GLOBALIZATION_PREDEFINED_CULTURES_ONLY", None
    )
    if mode in ("environment", "env_removed", "env_removed_permissive"):
        environment["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"
    if mode == "env_removed_permissive":
        environment["DOTNET_SYSTEM_GLOBALIZATION_PREDEFINED_CULTURES_ONLY"] = (
            "false"
        )
    result = subprocess.run(
        [
            sys.executable,
            str(tests / "fixtures/uvtools_existing_runtime.py"),
            mode,
            str(runtime),
            str(tests / "test_data/models/sla/prusa-native-estimate.sl1"),
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        env=environment,
        timeout=60,
        check=True,
    )
    assert expected in result.stdout

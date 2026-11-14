import os
import runpy
import struct
import subprocess
import sys
from pathlib import Path

import pytest

import pysl1c3r
from pysl1c3r import DragonfruitSlicer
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
def test_uvtools_missing_ssl_does_not_terminate_process(tmp_path: Path) -> None:
    package = Path(pysl1c3r.__file__).resolve().parent
    runtime = package / "engines/uvtools"
    if not (runtime / "uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    for name in ("data", "uc", "i18n"):
        library = f"libicu{name}.so.72.1.0.3"
        (tmp_path / library).symlink_to(runtime / library)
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
    assert result.stdout.count("libssl.so.3") == 2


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

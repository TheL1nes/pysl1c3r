import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

import pysl1c3r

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

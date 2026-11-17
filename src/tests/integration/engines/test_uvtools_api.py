import runpy
import subprocess
import sys
from pathlib import Path

import pytest

import slicer_engine

__all__: list[str] = []


@pytest.mark.native_slicer
def test_uvtools_archive_api(monkeypatch: pytest.MonkeyPatch) -> None:
    package = Path(slicer_engine.__file__).resolve().parent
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
    package = Path(slicer_engine.__file__).resolve().parent
    if not (package / "engines/uvtools/uvtools_probe.so").is_file():
        pytest.skip("UVTools native binding is not installed")
    if partial:
        data = "libicudata.so.72.1.0.3"
        (tmp_path / data).symlink_to(package / "engines/uvtools" / data)

    code = """\
import sys
from slicer_engine.engines.uvtools import IcuRuntimeError, uvtools_probe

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

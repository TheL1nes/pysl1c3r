import runpy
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

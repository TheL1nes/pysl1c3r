import subprocess
import sys
from pathlib import Path

import pytest

from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from scripts import macos_native_notices

__all__: list[str] = []

pytestmark = pytest.mark.skipif(
    sys.platform != "darwin", reason="Mach-O linkage is macOS-specific"
)

SCRIPT = Path(macos_native_notices.__file__).with_name(
    "check_macos_shared_links.sh"
)


def test_accepts_shared_bindings(tmp_path: Path) -> None:
    for engine, module in (("prusa", prusa), ("orca", orca)):
        directory = tmp_path / f"pysl1c3r/engines/{engine}_slicer"
        directory.mkdir(parents=True)
        assert module.__file__ is not None
        binding = Path(module.__file__)
        (directory / binding.name).symlink_to(binding)
    subprocess.run(["bash", str(SCRIPT), str(tmp_path), "all"], check=True)


def test_rejects_binding_without_shared_libraries(tmp_path: Path) -> None:
    prusa_directory = tmp_path / "pysl1c3r/engines/prusa_slicer"
    prusa_directory.mkdir(parents=True)
    prusa_binding = Path(prusa.__file__)
    (prusa_directory / prusa_binding.name).symlink_to(prusa_binding)
    orca_directory = tmp_path / "pysl1c3r/engines/orca_slicer"
    orca_directory.mkdir(parents=True)
    subprocess.run(
        [
            "clang",
            "-x",
            "c",
            "-dynamiclib",
            "-o",
            str(orca_directory / "orca.so"),
            "-",
        ],
        input="int probe(void) { return 1; }\n",
        text=True,
        check=True,
    )
    result = subprocess.run(
        ["bash", str(SCRIPT), str(tmp_path), "all"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "macOS orca must link shared libgmp" in result.stderr


def test_rejects_missing_binding(tmp_path: Path) -> None:
    result = subprocess.run(
        ["bash", str(SCRIPT), str(tmp_path), "orca"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Expected one macOS orca binding" in result.stderr

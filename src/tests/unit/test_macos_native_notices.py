import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import macos_native_notices
from scripts.macos_native_notices import copy_notices

__all__ = []


def test_homebrew_library_notices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = tmp_path / "brew/Cellar/xz/5.8.4"
    library = package / "lib/liblzma.dylib"
    library.parent.mkdir(parents=True)
    library.write_bytes(b"library")
    (package / "COPYING").write_text("license")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, str(library)
        ),
    )
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda *args, **kwargs: str(tmp_path / "brew"),
    )

    output = tmp_path / "output"
    monkeypatch.setattr(
        sys, "argv", ["macos_native_notices", str(tmp_path), str(output)]
    )
    runpy.run_path(macos_native_notices.__file__, run_name="__main__")

    assert (output / "xz/5.8.4/COPYING").read_text() == "license"
    assert json.loads((output / "libraries.json").read_text()) == {
        library.name: "xz/5.8.4"
    }

    (package / "COPYING").unlink()
    with pytest.raises(ValueError, match="No license files found for xz"):
        copy_notices(tmp_path, output)

    invalid = package.parent / "invalid.dylib"
    invalid.write_bytes(b"library")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, str(invalid)
        ),
    )
    with pytest.raises(ValueError, match="Invalid Homebrew library path"):
        copy_notices(tmp_path, output)


def test_external_library_notices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "brew/Cellar").mkdir(parents=True)
    library = tmp_path / "libexample.dylib"
    library.write_bytes(b"library")
    notices = tmp_path / "notices" / library.name
    notices.mkdir(parents=True)
    (notices / "LICENSE").write_text("license")
    monkeypatch.setenv("SLICER_ENGINE_MACOS_NOTICES", str(notices.parent))
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, str(library)
        ),
    )
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda *args, **kwargs: str(tmp_path / "brew"),
    )

    output = tmp_path / "output"
    copy_notices(tmp_path, output)

    assert (
        output / "external" / library.name / "LICENSE"
    ).read_text() == "license"
    assert json.loads((output / "libraries.json").read_text()) == {
        library.name: f"external/{library.name}"
    }

    (notices / "LICENSE").unlink()
    with pytest.raises(ValueError, match="No license files found"):
        copy_notices(tmp_path, output)

    monkeypatch.delenv("SLICER_ENGINE_MACOS_NOTICES")
    with pytest.raises(ValueError, match="Not a Homebrew library"):
        copy_notices(tmp_path, output)

    (notices / "LICENSE").write_text("license")
    monkeypatch.setenv("SLICER_ENGINE_MACOS_NOTICES", str(notices.parent))
    other = tmp_path / "other" / library.name
    other.parent.mkdir()
    other.write_bytes(b"different library")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, f"{library}\n{other}"
        ),
    )
    with pytest.raises(ValueError, match="Conflicting libraries"):
        copy_notices(tmp_path, output)

import re
import subprocess
from pathlib import Path
from typing import Literal

import pytest

from scripts.check_native_source import PATCHES, ROOT, check_native_source

__all__: list[str] = []


@pytest.mark.parametrize(("backend", "branch"), [("prusa", 1), ("orca", 2)])
def test_source_checker_uses_cmake_patches(
    backend: Literal["prusa", "orca"], branch: int
) -> None:
    cmake = (ROOT / "src/native/core/CMakeLists.txt").read_text()
    branches = re.search(
        r'if\(SLICER_ENGINE_BACKEND STREQUAL "prusa"\)(.*?)'
        r"else\(\)(.*?)endif\(\)",
        cmake,
        re.DOTALL,
    )
    assert branches is not None
    names = re.findall(
        r'"\$\{CMAKE_CURRENT_SOURCE_DIR\}/([^"/]+\.patch)"',
        branches.group(branch),
    )
    assert set(PATCHES[backend]) == {f"{backend}.patch", *names}


def test_native_source_allows_only_pinned_patches(tmp_path: Path):
    source = tmp_path / "source"
    source.mkdir()
    subprocess.run(["git", "init", "-q", str(source)], check=True)
    (source / "tracked.txt").write_text("original\n")
    (source / ".gitignore").write_text("ignored.bin\n")
    subprocess.run(["git", "-C", str(source), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(source),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "initial",
        ],
        check=True,
    )
    revision = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    (source / "tracked.txt").write_text("patched\n")
    patch = tmp_path / "allowed.patch"
    patch.write_bytes(
        subprocess.check_output(["git", "-C", str(source), "diff"])
    )
    subprocess.run(
        ["git", "-C", str(source), "restore", "tracked.txt"], check=True
    )

    check_native_source(source, revision, (patch,))
    subprocess.run(["git", "-C", str(source), "apply", str(patch)], check=True)
    index = (source / ".git/index").read_bytes()
    check_native_source(source, revision, (patch,))
    assert (source / ".git/index").read_bytes() == index
    assert (source / "tracked.txt").read_text() == "patched\n"

    (source / "tracked.txt").write_text("patched\nunexpected\n")
    with pytest.raises(ValueError, match=r"source (files|patch)"):
        check_native_source(source, revision, (patch,))
    (source / "tracked.txt").write_text("patched\n")
    for name in ("untracked.txt", "ignored.bin"):
        (source / name).write_text("unexpected")
        with pytest.raises(ValueError, match="Unexpected source files"):
            check_native_source(source, revision, (patch,))
        (source / name).unlink()
    with pytest.raises(ValueError, match="Unexpected source revision"):
        check_native_source(source, "0" * 40, (patch,))

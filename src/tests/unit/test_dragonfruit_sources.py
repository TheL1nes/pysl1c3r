import os
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

__all__: list[str] = []


def test_source_bundle_excludes_local_cargo_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = tmp_path / "src/native/dragonfruit"
    (project / "target/debug").mkdir(parents=True)
    (project / ".cargo").mkdir()
    (project / ".git").mkdir()
    (project / "Cargo.toml").write_text("[package]\nname = 'example'\n")
    (project / ".gitignore").write_text("target\n")
    (project / "target/debug/build-output").write_text("binary")
    (project / ".cargo/credentials.toml").write_text("secret")
    (project / ".git/config").write_text("local git configuration")
    (tmp_path / "rust-toolchain.toml").write_text("[toolchain]\n")

    script = tmp_path / "scripts/dragonfruit/package_sources"
    script.parent.mkdir(parents=True)
    shutil.copy(
        Path(__file__).resolve().parents[3]
        / "scripts/dragonfruit/package_sources",
        script,
    )
    binary = tmp_path / "bin"
    binary.mkdir()
    cargo = binary / "cargo"
    cargo.write_text("#!/bin/sh\nmkdir -p ../vendor/example\n")
    cargo.chmod(0o755)
    monkeypatch.setenv("PATH", f"{binary}{os.pathsep}{os.environ['PATH']}")

    archive = tmp_path / "sources.tar.gz"
    subprocess.run(["bash", str(script), str(archive)], check=True)
    with tarfile.open(archive) as bundle:
        names = bundle.getnames()
        assert "project/Cargo.toml" in names
        assert "project/.gitignore" in names
        assert "project/.cargo/config.toml" in names
        assert "project/.cargo/credentials.toml" not in names
        assert "project/.git/config" not in names
        assert "project/target/debug/build-output" not in names

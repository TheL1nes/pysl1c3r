import os
import subprocess
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Literal

import pytest

from scripts.backend_releases import BackendRelease
from scripts.prepare_backend_update import prepare_backend_update
from scripts.update_upstream_hashes import ROOT

__all__: list[str] = []


def commit_changes(directory: Path) -> None:
    subprocess.run(["git", "-C", str(directory), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(directory),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            f"core.hooksPath={os.devnull}",
            "commit",
            "-qm",
            "Test",
        ],
        check=True,
    )


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "tracked").write_text("original")
    commit_changes(tmp_path)
    return tmp_path


@pytest.mark.parametrize("backend", ["prusa", "orca", "dragonfruit"])
def test_prepare_backend_update(
    backend: Literal["prusa", "orca", "dragonfruit"],
    checkout: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    release = BackendRelease(
        backend=backend,
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.plan_update",
        lambda *args: {"src/native/core/revision.txt": "updated\n"},
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.prepare_dragonfruit",
        lambda *args: {Path("core/source.rs"): b"updated\n"},
    )

    # when
    assert prepare_backend_update(backend, checkout) == release

    # then
    path = (
        "src/native/dragonfruit/core/source.rs"
        if backend == "dragonfruit"
        else "src/native/core/revision.txt"
    )
    assert (checkout / path).read_text() == "updated\n"
    with pytest.raises(ValueError, match="clean checkout"):
        prepare_backend_update(backend, checkout)


@pytest.mark.parametrize("status", ["current", "ahead", "diverged"])
def test_prepare_backend_rejects_non_updates(
    status: Literal["current", "ahead", "diverged"],
    checkout: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    release = BackendRelease(
        backend="orca",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status=status,
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )

    # when and then
    if status == "current":
        assert prepare_backend_update("orca", checkout) == release
    else:
        with pytest.raises(ValueError, match="Upstream history"):
            prepare_backend_update("orca", checkout)


def test_prepare_backend_does_not_apply_plan_after_concurrent_change(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    release = BackendRelease(
        backend="prusa",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )

    def plan(*args: str | Path) -> dict[str, str]:
        (checkout / "other-change").write_text("user data")
        return {"revision.txt": "updated"}

    monkeypatch.setattr("scripts.prepare_backend_update.plan_update", plan)

    # when and then
    with pytest.raises(ValueError, match="Checkout changed"):
        prepare_backend_update("prusa", checkout)
    assert not (checkout / "revision.txt").exists()
    assert (checkout / "other-change").read_text() == "user data"


def test_prepare_backend_rejects_concurrent_commit(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    release = BackendRelease(
        backend="orca",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )

    def plan(*args: str | Path) -> dict[str, str]:
        (checkout / "tracked").write_text("new commit")
        commit_changes(checkout)
        return {"revision.txt": "updated"}

    monkeypatch.setattr("scripts.prepare_backend_update.plan_update", plan)

    # when and then
    with pytest.raises(ValueError, match="Checkout changed"):
        prepare_backend_update("orca", checkout)
    assert not (checkout / "revision.txt").exists()


@pytest.mark.parametrize("valid", [True, False])
def test_prepare_backend_accepts_only_matching_renovate_version(
    valid: bool, checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    versions = checkout / "scripts/backend_versions.txt"
    versions.parent.mkdir()
    versions.write_text(
        "prusa prusa3d/PrusaSlicer version_1.0.0 version_1.0.0\n"
        "orca SoftFever/OrcaSlicer v1.0.0 v1.0.0\n"
    )
    commit_changes(checkout)
    versions.write_text(
        "prusa prusa3d/PrusaSlicer version_2.0.0 version_1.0.0\n"
        f"orca SoftFever/OrcaSlicer {'v1.0.0' if valid else 'v2.0.0'} v1.0.0\n"
    )
    release = BackendRelease(
        backend="prusa",
        version="version_2.0.0",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.plan_update",
        lambda *args: {"revision.txt": "updated"},
    )

    # when and then
    if valid:
        assert (
            prepare_backend_update("prusa", checkout, renovate=True) == release
        )
        assert (checkout / "revision.txt").read_text() == "updated"
    else:
        with pytest.raises(ValueError, match="version does not match"):
            prepare_backend_update("prusa", checkout, renovate=True)
        assert not (checkout / "revision.txt").exists()


def test_prepare_backend_rejects_concurrent_renovate_file_change(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    versions = checkout / "scripts/backend_versions.txt"
    versions.parent.mkdir()
    versions.write_text(
        "prusa prusa3d/PrusaSlicer version_1.0.0 version_1.0.0\n"
    )
    commit_changes(checkout)
    versions.write_text(
        "prusa prusa3d/PrusaSlicer version_2.0.0 version_1.0.0\n"
    )
    release = BackendRelease(
        backend="prusa",
        version="version_2.0.0",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.prepare_backend_update.check_release", lambda *args: release
    )

    def plan(*args: str | Path) -> dict[str, str]:
        versions.write_text("concurrent change\n")
        return {"revision.txt": "updated"}

    monkeypatch.setattr("scripts.prepare_backend_update.plan_update", plan)

    # when and then
    with pytest.raises(ValueError, match="Checkout changed"):
        prepare_backend_update("prusa", checkout, renovate=True)
    assert versions.read_text() == "concurrent change\n"
    assert not (checkout / "revision.txt").exists()


@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_prepare_backend_updates_real_revision_and_download_hashes(
    backend: Literal["prusa", "orca"],
    checkout: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    cmake = checkout / "CMakeLists.txt"
    cmake.write_bytes((ROOT / "CMakeLists.txt").read_bytes())
    revision = checkout / "src/native/core" / f"{backend}-revision.txt"
    revision.parent.mkdir(parents=True)
    revision.write_text("a" * 40 + "\n")
    commit_changes(checkout)

    def github(path: str) -> bytes:
        if path.endswith("/releases/latest"):
            return b'{"tag_name":"v2","draft":false,"prerelease":false}'
        if "/commits/" in path:
            return b'{"sha":"' + b"b" * 40 + b'"}'
        return b'{"status":"ahead"}'

    downloads: list[str] = []

    def download(url: str, *, timeout: int) -> BytesIO:
        assert timeout == 120
        downloads.append(url)
        return BytesIO(url.encode())

    monkeypatch.setattr("scripts.backend_releases.github", github)
    monkeypatch.setattr("scripts.update_upstream_hashes.urlopen", download)

    # when
    release = prepare_backend_update(backend, checkout)

    # then
    assert release.version == "v2"
    assert release.latest_revision == "b" * 40
    assert release.status == "update"
    assert revision.read_text() == "b" * 40 + "\n"
    assert len(downloads) == (2 if backend == "prusa" else 3)
    assert all("b" * 40 in url for url in downloads)
    assert all(
        sha256(url.encode()).hexdigest() in cmake.read_text()
        for url in downloads
    )

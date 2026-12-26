import subprocess
import sys
from email.message import Message
from io import BytesIO
from pathlib import Path
from typing import Literal, TextIO
from urllib.error import HTTPError

import pytest

from scripts.backend_releases import BackendRelease
from scripts.refresh_backend import (
    finish_renovate,
    prusa_profiles_digest,
    refresh_backend,
    refresh_orca_profiles,
)

__all__: list[str] = []


@pytest.mark.parametrize("backend", ["prusa", "orca", "dragonfruit"])
def test_refresh_builds_and_regenerates_updated_backend(
    backend: Literal["prusa", "orca", "dragonfruit"],
    tmp_path: Path,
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
    native = tmp_path / "src/native/core"
    native.mkdir(parents=True)
    (native / "prusa-revision.txt").write_text("c" * 40)
    calls: list[list[str]] = []
    profiles: list[Path] = []

    def run(
        command: list[str],
        *,
        cwd: Path,
        env: dict[str, str],
        stdout: TextIO,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        assert cwd == tmp_path and check
        assert stdout is sys.stderr
        assert env["SLICER_ENGINE_BACKEND"] == backend
        assert "SLICER_ENGINE_NATIVE_DIRECTORY" not in env
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(
        "scripts.refresh_backend.prepare_backend_update",
        lambda backend, root, *, renovate: release,
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.prusa_profiles_digest", lambda *args: b"same"
    )
    monkeypatch.setattr("scripts.refresh_backend.subprocess.run", run)
    monkeypatch.setattr(
        "scripts.refresh_backend.platform.system", lambda: "Linux"
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.refresh_orca_profiles",
        lambda root, source, build, env: profiles.append(source),
    )
    monkeypatch.setenv("SLICER_ENGINE_NATIVE_DIRECTORY", "/old/bindings")

    # when
    assert refresh_backend(backend, tmp_path) == release

    # then
    assert any(
        command[:2] == ["bash", "scripts/build_wheel.sh"] for command in calls
    )
    generator = next(
        command for command in calls if command[1].endswith("generate_schemas")
    )
    engine = {
        "prusa": "prusaslicer",
        "orca": "orcaslicer",
        "dragonfruit": "dragonfruit",
    }[backend]
    assert Path(generator[1]).parent.name == engine
    assert ("--input-only" in generator) == (backend != "dragonfruit")
    assert any(command[:2] == ["cargo", "update"] for command in calls) == (
        backend == "dragonfruit"
    )
    assert bool(profiles) == (backend == "orca")


def test_refresh_skips_current_and_rejects_changed_prusa_profiles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    release = BackendRelease(
        backend="prusa",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="current",
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.prepare_backend_update",
        lambda backend, root, *, renovate: release,
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.prusa_profiles_digest",
        lambda revision: revision.encode(),
    )

    # when and then
    assert refresh_backend("prusa", tmp_path) == release
    release.status = "update"
    with pytest.raises(ValueError, match="profiles changed"):
        refresh_backend("prusa", tmp_path)


def test_prusa_profile_digest_reads_upstream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    urls: list[str] = []

    def download(url: str, *, timeout: int) -> BytesIO:
        assert timeout == 120
        urls.append(url)
        return BytesIO(b"profile")

    monkeypatch.setattr("scripts.refresh_backend.urlopen", download)

    # when and then
    assert prusa_profiles_digest("a" * 40) == prusa_profiles_digest("b" * 40)
    assert all("/resources/profiles/PrusaResearch.ini" in url for url in urls)


def test_orca_profile_updater_uses_the_published_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.0.2"\n')
    calls: list[list[str]] = []

    def run(
        command: list[str],
        *,
        cwd: Path,
        env: dict[str, str],
        stdout: TextIO,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr("scripts.refresh_backend.subprocess.run", run)
    monkeypatch.setattr(
        "scripts.refresh_backend.subprocess.check_output",
        lambda command, *, text: "/pybind11\n",
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.platform.system", lambda: "Linux"
    )

    # when
    refresh_orca_profiles(tmp_path, tmp_path / "source", tmp_path / "build", {})

    # then
    assert calls[-1][:6] == [
        "uv",
        "run",
        "--no-project",
        "--with",
        "pysl1c3r==1.0.2",
        "python",
    ]
    assert str(tmp_path / "build/package/orca") in calls[0]
    assert "-DSLICER_ENGINE_BUILD_PROFILE_RESOLVER=ON" in calls[0]


def test_refresh_stops_when_native_build_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    release = BackendRelease(
        backend="dragonfruit",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "build_wheel.sh").write_text(
        'head -c 12000000 /dev/zero >&2\necho "build failed"\nexit 17\n'
    )
    run_build = subprocess.run
    calls: list[list[str]] = []

    def run(
        command: list[str],
        *,
        cwd: Path,
        env: dict[str, str],
        stdout: TextIO,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        if command[0] == "bash":
            return run_build(
                command, cwd=cwd, capture_output=True, check=check, text=True
            )
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(
        "scripts.refresh_backend.prepare_backend_update",
        lambda backend, root, *, renovate: release,
    )
    monkeypatch.setattr("scripts.refresh_backend.subprocess.run", run)

    monkeypatch.setattr(
        "scripts.refresh_backend.verify_published_version", lambda root: "1.1.0"
    )
    (scripts / "backend_versions.txt").write_text(
        "dragonfruit Open-Resin-Alliance/DragonFruit v2 v1\n"
    )

    # when
    with pytest.raises(subprocess.CalledProcessError) as failure:
        refresh_backend("dragonfruit", tmp_path, renovate=True)

    # then
    assert failure.value.returncode == 17
    assert len(failure.value.stdout) <= 65536 and not failure.value.stderr
    assert failure.value.stdout.endswith("build failed\n")
    assert [command[0] for command in calls] == ["cargo", "bash"]


def test_renovate_marks_version_after_build_and_patch_bump(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    versions = scripts / "backend_versions.txt"
    versions.write_text("dragonfruit Open-Resin-Alliance/DragonFruit v2 v1\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.0.0"\n')
    release = BackendRelease(
        backend="dragonfruit",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    calls: list[list[str]] = []

    class Response(BytesIO):
        status = 200

    def run(
        command: list[str],
        *,
        cwd: Path,
        env: dict[str, str],
        stdout: TextIO,
        check: bool,
    ) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        assert versions.read_text().endswith("v2 v1\n")
        if command[0] == "uv":
            (tmp_path / "pyproject.toml").write_text(
                '[project]\nversion = "1.0.1"\n'
            )
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(
        "scripts.refresh_backend.prepare_backend_update",
        lambda backend, root, *, renovate: release,
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.urlopen", lambda *args, **kwargs: Response()
    )
    monkeypatch.setattr("scripts.refresh_backend.subprocess.run", run)

    # when
    refresh_backend("dragonfruit", tmp_path, renovate=True)

    # then
    assert calls[-1] == ["uv", "version", "--no-sync", "--bump", "patch"]
    assert versions.read_text().endswith("v2 v2\n")


def test_renovate_does_not_mark_a_failed_patch_bump(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    versions = scripts / "backend_versions.txt"
    versions.write_text("dragonfruit Open-Resin-Alliance/DragonFruit v2 v1\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.0.0"\n')
    release = BackendRelease(
        backend="dragonfruit",
        version="v2",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    monkeypatch.setattr(
        "scripts.refresh_backend.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0),
    )

    # when and then
    with pytest.raises(ValueError, match="not increased by one patch"):
        finish_renovate(tmp_path, release, {}, versions.read_bytes(), "1.0.0")
    assert versions.read_text().endswith("v2 v1\n")


def test_renovate_rejects_an_unpublished_base_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.1.0"\n')

    def missing(url: str, *, timeout: int) -> BytesIO:
        raise HTTPError(url, 404, "Not found", Message(), None)

    monkeypatch.setattr("scripts.refresh_backend.urlopen", missing)

    # when and then
    with pytest.raises(HTTPError, match="404"):
        refresh_backend("prusa", tmp_path, renovate=True)

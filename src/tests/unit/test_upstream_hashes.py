from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.error import URLError

import pytest

from scripts.update_upstream_hashes import ROOT, plan_update, update_hashes

__all__: list[str] = []


@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_update_hashes_uses_pinned_revision(
    backend: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    cmake = tmp_path / "CMakeLists.txt"
    original = (ROOT / "CMakeLists.txt").read_text()
    cmake.write_text(original)
    urls: list[str] = []

    def download(url: str, *, timeout: int) -> BytesIO:
        assert timeout == 120
        urls.append(url)
        return BytesIO(url.encode())

    monkeypatch.setattr("scripts.update_upstream_hashes.urlopen", download)
    revision = "a" * 40

    # when
    if backend == "prusa":
        count = update_hashes(cmake, "prusa", revision)
    else:
        count = update_hashes(cmake, "orca", revision)

    # then
    assert count == len(urls) == (2 if backend == "prusa" else 3)
    assert all(revision in url for url in urls)
    for url in urls:
        assert sha256(url.encode()).hexdigest() in cmake.read_text()


def test_update_hashes_does_not_write_after_download_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    cmake = tmp_path / "CMakeLists.txt"
    original = (ROOT / "CMakeLists.txt").read_text()
    cmake.write_text(original)
    calls = 0

    def download(url: str, *, timeout: int) -> BytesIO:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise URLError("unavailable")
        return BytesIO(url.encode())

    monkeypatch.setattr("scripts.update_upstream_hashes.urlopen", download)

    # when
    with pytest.raises(URLError):
        update_hashes(cmake, "prusa", "a" * 40)

    # then
    assert cmake.read_text() == original


def test_update_hashes_rejects_invalid_revision_and_download(
    tmp_path: Path,
) -> None:
    # given
    cmake = tmp_path / "CMakeLists.txt"
    cmake.write_text('file(DOWNLOAD "https://example.com/${prusa_revision}")')

    # when and then
    with pytest.raises(ValueError, match="full Git commit"):
        update_hashes(cmake, "prusa", "main")
    with pytest.raises(ValueError, match="Invalid prusa download"):
        update_hashes(cmake, "prusa", "a" * 40)
    with pytest.raises(ValueError, match="No orca downloads"):
        update_hashes(cmake, "orca", "a" * 40)


def test_plan_update_returns_atomic_commit_contents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    native = tmp_path / "src/native/core"
    native.mkdir(parents=True)
    revision = native / "prusa-revision.txt"
    revision.write_text("a" * 40 + "\n")
    cmake = tmp_path / "CMakeLists.txt"
    original = (ROOT / "CMakeLists.txt").read_text()
    cmake.write_text(original)
    monkeypatch.setattr(
        "scripts.update_upstream_hashes.urlopen",
        lambda url, *, timeout: BytesIO(url.encode()),
    )

    # when
    changes = plan_update(tmp_path, "prusa", "a" * 40, "b" * 40)

    # then
    assert changes["src/native/core/prusa-revision.txt"] == "b" * 40 + "\n"
    assert changes["CMakeLists.txt"] != original
    assert cmake.read_text() == original
    assert revision.read_text() == "a" * 40 + "\n"
    with pytest.raises(ValueError, match="Pinned revision changed"):
        plan_update(tmp_path, "prusa", "c" * 40, "b" * 40)
    with pytest.raises(ValueError, match="already pinned"):
        plan_update(tmp_path, "prusa", "a" * 40, "a" * 40)

    def download_after_revision_changes(url: str, *, timeout: int) -> BytesIO:
        revision.write_text("c" * 40 + "\n")
        return BytesIO(url.encode())

    monkeypatch.setattr(
        "scripts.update_upstream_hashes.urlopen",
        download_after_revision_changes,
    )
    with pytest.raises(ValueError, match="changed while preparing"):
        plan_update(tmp_path, "prusa", "a" * 40, "b" * 40)
    assert cmake.read_text() == original

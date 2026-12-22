from pathlib import Path
from typing import Literal

import pytest
from pydantic import ValidationError

from scripts.backend_releases import check_release

__all__: list[str] = []


@pytest.mark.parametrize("backend", ["prusa", "orca", "dragonfruit"])
def test_check_release_uses_current_native_revision(
    backend: Literal["prusa", "orca", "dragonfruit"],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    native = tmp_path / "src/native"
    (native / "core").mkdir(parents=True)
    (native / "dragonfruit/core").mkdir(parents=True)
    (native / "core" / f"{backend}-revision.txt").write_text("a" * 40)
    (native / "dragonfruit/core/SOURCES.json").write_text(
        '{"revision":"' + "a" * 40 + '"}'
    )
    requests: list[str] = []

    def github(path: str) -> bytes:
        requests.append(path)
        if path.endswith("/releases/latest"):
            return b'{"tag_name":"v2.0.0","draft":false,"prerelease":false}'
        if "/commits/" in path:
            return b'{"sha":"' + b"b" * 40 + b'"}'
        return b'{"status":"ahead"}'

    monkeypatch.setattr("scripts.backend_releases.github", github)

    # when
    result = check_release(backend, tmp_path)

    # then
    assert result.backend == backend
    assert result.version == "v2.0.0"
    assert result.current_revision == "a" * 40
    assert result.latest_revision == "b" * 40
    assert result.status == "update"
    assert requests[-1].endswith("/compare/" + "a" * 40 + "..." + "b" * 40)


@pytest.mark.parametrize(
    ("comparison", "expected"),
    [("behind", "ahead"), ("diverged", "diverged"), ("identical", "current")],
)
def test_check_release_does_not_downgrade_or_guess(
    comparison: str,
    expected: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    directory = tmp_path / "src/native/core"
    directory.mkdir(parents=True)
    (directory / "prusa-revision.txt").write_text("a" * 40)

    def github(path: str) -> bytes:
        if path.endswith("/releases/latest"):
            return b'{"tag_name":"v2.0.0","draft":false,"prerelease":false}'
        if "/commits/" in path:
            return b'{"sha":"' + b"b" * 40 + b'"}'
        return ('{"status":"' + comparison + '"}').encode()

    monkeypatch.setattr("scripts.backend_releases.github", github)

    # when
    result = check_release("prusa", tmp_path)

    # then
    assert result.status == expected


def test_check_release_skips_identical_and_rejects_prereleases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    directory = tmp_path / "src/native/core"
    directory.mkdir(parents=True)
    (directory / "prusa-revision.txt").write_text("a" * 40)

    def github(path: str) -> bytes:
        if path.endswith("/releases/latest"):
            return b'{"tag_name":"v2.0.0","draft":false,"prerelease":false}'
        assert "/commits/" in path
        return b'{"sha":"' + b"a" * 40 + b'"}'

    monkeypatch.setattr("scripts.backend_releases.github", github)

    # when and then
    assert check_release("prusa", tmp_path).status == "current"
    monkeypatch.setattr(
        "scripts.backend_releases.github",
        lambda path: b'{"tag_name":"v3.0.0-rc","draft":false,"prerelease":true}',
    )
    with pytest.raises(ValidationError):
        check_release("prusa", tmp_path)

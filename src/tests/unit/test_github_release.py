import subprocess
from contextlib import AbstractContextManager, nullcontext
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from scripts import github_release

__all__: list[str] = []


def test_publish_releases_creates_missing_releases(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    changelog = "# Changelog\n\n## 1.0.2 — 2026-01-01\n\n- Fix preview\n"
    requests: list[Request] = []

    def request_url(request: Request) -> AbstractContextManager[None]:
        requests.append(request)
        if request.full_url.endswith("/tags/1.0.2"):
            raise HTTPError(request.full_url, 404, "Not Found", Message(), None)
        return nullcontext()

    monkeypatch.setattr(github_release, "urlopen", request_url)

    # when
    github_release.publish_releases(changelog, ["1.0.1", "1.0.2"], "token")

    # then
    assert [request.get_method() for request in requests] == [
        "GET",
        "GET",
        "POST",
    ]
    assert requests[2].data == (
        b'{"tag_name": "1.0.2", "name": "1.0.2", "body": "- Fix preview"}'
    )


def test_publish_releases_does_not_ignore_authentication_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    def request_url(request: Request) -> AbstractContextManager[None]:
        raise HTTPError(request.full_url, 403, "Forbidden", Message(), None)

    monkeypatch.setattr(github_release, "urlopen", request_url)

    # when / then
    with pytest.raises(HTTPError, match="403"):
        github_release.publish_releases("# Changelog\n", ["1.0.2"], "token")


def test_publish_mirrors_history_without_replacing_github_commits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    source = tmp_path / "source"
    source.mkdir()
    monkeypatch.chdir(source)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.org")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.org")
    monkeypatch.setenv("GITHUB_TOKEN", "token")
    monkeypatch.setattr(github_release, "LFS_PATH", "model.stl")

    subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
    (source / ".gitattributes").write_text("*.patch -whitespace\n")
    (source / "model.stl").write_text("model")
    (source / "CHANGELOG.md").write_text("# Changelog\n")
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "initial"], check=True)
    first = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True
    ).strip()
    subprocess.run(["git", "tag", "1.0.0"], check=True)
    (source / "CHANGELOG.md").write_text("# Changelog\n\n## 1.0.1 — today\n")
    subprocess.run(["git", "commit", "-qam", "release"], check=True)
    subprocess.run(["git", "tag", "1.0.1"], check=True)
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"], check=True
    )

    github_work = tmp_path / "github-work"
    subprocess.run(
        ["git", "clone", "-q", str(source), str(github_work)], check=True
    )
    subprocess.run(
        ["git", "checkout", "-q", "1.0.0"], cwd=github_work, check=True
    )
    (github_work / ".gitattributes").write_text("*.stl filter=lfs\n")
    (github_work / "model.stl").write_text("LFS pointer")
    subprocess.run(
        ["git", "commit", "-qam", "LFS"], cwd=github_work, check=True
    )
    github_base = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=github_work, text=True
    ).strip()
    subprocess.run(
        ["git", "branch", "-f", "main", "HEAD"], cwd=github_work, check=True
    )
    subprocess.run(
        ["git", "tag", "-d", "1.0.1"],
        cwd=github_work,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "checkout", "-q", "main"], cwd=github_work, check=True
    )
    github = tmp_path / "github.git"
    subprocess.run(
        ["git", "clone", "-q", "--bare", str(github_work), str(github)],
        check=True,
    )
    monkeypatch.setattr(github_release, "BASES", {first: github_base})
    monkeypatch.setattr(github_release, "GITHUB", str(github))
    published: list[str] = []

    def publish_releases(
        changelog: str, versions: list[str], token: str
    ) -> None:
        assert "1.0.1" in changelog
        assert token == "token"
        published.extend(versions)

    monkeypatch.setattr(github_release, "publish_releases", publish_releases)

    # when
    github_release.publish()
    github_release.publish()

    # then
    mirrored = subprocess.check_output(
        ["git", "--git-dir", str(github), "rev-parse", "main"], text=True
    ).strip()
    subprocess.run(
        [
            "git",
            "--git-dir",
            str(github),
            "merge-base",
            "--is-ancestor",
            github_base,
            mirrored,
        ],
        check=True,
    )
    assert (
        subprocess.check_output(
            ["git", "--git-dir", str(github), "show", "main:model.stl"],
            text=True,
        )
        == "LFS pointer"
    )
    assert (
        subprocess.check_output(
            ["git", "--git-dir", str(github), "rev-parse", "1.0.1"], text=True
        ).strip()
        == mirrored
    )
    assert published == ["1.0.1", "1.0.1"]

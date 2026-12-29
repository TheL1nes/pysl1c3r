"""Mirror the GitLab release history and publish GitHub releases."""

import json
import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

__all__ = ["publish"]

GITHUB = "https://github.com/TheL1nes/pysl1c3r.git"
API = "https://api.github.com/repos/TheL1nes/pysl1c3r/releases"
# GitHub's LFS history preserves these commits with different IDs.
BASES = {
    "5ed4cc86886d0e5c5249d624046b19a6f729cd47": "9fae9233fbd11935195873e7cac6e97d0490594f",
    "f33bd2439ac66a4c9d92398a8844b18b5490d931": "a58be2be4bd7d875056fb0fcd127ca70431de195",
}
LFS_PATH = "src/tests/test_data/raw_data/fdm_stls/62-smk-inv-200.stl"


def git(
    *args: str,
    directory: Path | None = None,
    environment: dict[str, str] | None = None,
) -> str:
    return subprocess.check_output(
        ["git", *args], cwd=directory, env=environment, text=True
    ).strip()


def publish() -> None:
    token = os.environ["GITHUB_TOKEN"]
    branch = os.environ.get("CI_DEFAULT_BRANCH", "main")
    root = Path(git("rev-parse", "--show-toplevel"))
    source = f"refs/remotes/origin/{branch}"
    git("merge-base", "--is-ancestor", "1.0.0", source, directory=root)
    subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            "1.0.0",
            source,
            "--",
            ".gitattributes",
            LFS_PATH,
        ],
        cwd=root,
        check=True,
    )

    with tempfile.TemporaryDirectory(prefix="github-release-") as temporary:
        work = Path(temporary)
        askpass = work / "askpass"
        askpass.write_text(
            '#!/bin/sh\ncase "$1" in *Username*) echo x-access-token;; '
            '*) printf "%s\\n" "$GITHUB_TOKEN";; esac\n',
            encoding="utf-8",
        )
        askpass.chmod(0o700)
        environment = os.environ | {
            "GIT_ASKPASS": str(askpass),
            "GIT_TERMINAL_PROMPT": "0",
        }
        github = work / "github.git"
        mirror = work / "mirror.git"
        git("init", "--bare", "-q", str(github))
        git(
            "fetch",
            "--quiet",
            "--filter=blob:none",
            GITHUB,
            branch,
            *BASES.values(),
            directory=github,
            environment=environment,
        )
        git("init", "--bare", "-q", str(mirror))
        objects = Path(
            git(
                "rev-parse",
                "--path-format=absolute",
                "--git-path",
                "objects",
                directory=root,
            )
        )
        (mirror / "objects/info/alternates").write_text(
            f"{objects}\n{github / 'objects'}\n", encoding="utf-8"
        )

        source_marks = work / "source.marks"
        mirror_marks = work / "mirror.marks"
        stream = subprocess.check_output(
            [
                "git",
                "fast-export",
                "--no-data",
                "--reference-excluded-parents",
                f"--export-marks={source_marks}",
                f"1.0.0..{source}",
            ],
            cwd=root,
        )
        for original, mapped in BASES.items():
            stream = stream.replace(
                f"from {original}\n".encode(), f"from {mapped}\n".encode()
            )
            stream = stream.replace(
                f"merge {original}\n".encode(), f"merge {mapped}\n".encode()
            )
        subprocess.run(
            ["git", "fast-import", "--quiet", f"--export-marks={mirror_marks}"],
            cwd=mirror,
            input=stream,
            check=True,
        )
        originals = dict(
            line.split() for line in source_marks.read_text().splitlines()
        )
        mapped = dict(
            line.split() for line in mirror_marks.read_text().splitlines()
        )
        commits = BASES | {
            original: mapped[mark] for mark, original in originals.items()
        }
        for original, rewritten in commits.items():
            if original in BASES:
                continue
            differences = set(
                git(
                    "diff", "--name-only", original, rewritten, directory=mirror
                ).splitlines()
            )
            if differences != {".gitattributes", LFS_PATH}:
                raise ValueError(
                    f"GitHub mirror differs from GitLab at {original}: {differences}"
                )
            parents = git(
                "show", "-s", "--format=%P", original, directory=root
            ).split()
            mirrored_parents = git(
                "show", "-s", "--format=%P", rewritten, directory=mirror
            ).split()
            if [commits[parent] for parent in parents] != mirrored_parents:
                raise ValueError(
                    f"GitHub mirror has incorrect parents at {original}"
                )
            for format_string in (
                "%B",
                "%an%n%ae%n%at%n%aI%n%cn%n%ce%n%ct%n%cI",
            ):
                if git(
                    "show",
                    "-s",
                    f"--format={format_string}",
                    original,
                    directory=root,
                ) != git(
                    "show",
                    "-s",
                    f"--format={format_string}",
                    rewritten,
                    directory=mirror,
                ):
                    raise ValueError(
                        f"GitHub mirror has incorrect metadata at {original}"
                    )

        tags = git(
            "tag", "--merged", source, "--sort=version:refname", directory=root
        ).splitlines()
        versions = [
            tag
            for tag in tags
            if re.fullmatch(r"[1-9]\d*\.\d+\.\d+", tag) and tag != "1.0.0"
        ]
        remote_tags = git(
            "ls-remote",
            "--refs",
            "--tags",
            GITHUB,
            directory=mirror,
            environment=environment,
        ).splitlines()
        remote = dict(line.split() for line in remote_tags)
        remote = {ref: sha for sha, ref in remote.items()}
        refspecs = [
            f"{commits[git('rev-parse', source, directory=root)]}:refs/heads/{branch}"
        ]
        for version in versions:
            revision = commits[
                git("rev-list", "-n", "1", version, directory=root)
            ]
            ref = f"refs/tags/{version}"
            if ref in remote and remote[ref] != revision:
                raise ValueError(
                    f"GitHub tag {version} points to a different commit"
                )
            refspecs.append(f"{revision}:{ref}")
        git(
            "push",
            "--atomic",
            GITHUB,
            *refspecs,
            directory=mirror,
            environment=environment,
        )

    publish_releases(
        git("show", f"{source}:CHANGELOG.md", directory=root), versions, token
    )


def publish_releases(changelog: str, versions: list[str], token: str) -> None:
    sections = re.split(r"(?m)^## ", changelog)
    for version in versions:
        request = Request(
            f"{API}/tags/{version}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
            },
        )
        try:
            with urlopen(request):
                continue
        except HTTPError as error:
            if error.code != 404:
                raise
        section = next(
            (part for part in sections if part.startswith(f"{version} ")), ""
        )
        body = (
            section.partition("\n")[2].strip()
            or f"https://pypi.org/project/pysl1c3r/{version}/"
        )
        data = json.dumps(
            {"tag_name": version, "name": version, "body": body}
        ).encode()
        request = Request(
            API,
            data=data,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
            },
        )
        with urlopen(request):
            logging.info("Created GitHub release %s", version)


if __name__ == "__main__":
    publish()

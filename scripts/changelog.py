"""Rebuild CHANGELOG.md from stable Git tags and GitLab merge commits."""

import re
import subprocess
from pathlib import Path

__all__ = ["changelog"]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def changelog() -> str:
    tags = git("tag", "--merged", "HEAD", "--sort=version:refname").splitlines()
    versions = [tag for tag in tags if re.fullmatch(r"[1-9]\d*\.\d+\.\d+", tag)]
    if not versions or versions[0] != "1.0.0":
        raise ValueError("Missing stable release history from 1.0.0")

    sections = []
    previous = "0.7.1"
    for version in versions:
        date = git("log", "-1", "--format=%cs", f"refs/tags/{version}")
        bodies = git(
            "log",
            "--merges",
            "--format=%b%x00",
            f"refs/tags/{previous}..refs/tags/{version}",
        )
        entries = []
        for body in bodies.split("\0"):
            match = re.search(r"^See merge request [\w./-]+!(\d+)$", body, re.M)
            if match:
                title = body.strip().splitlines()[0]
                entries.append(f"- {title} (!{match[1]})")
        if not entries:
            entries.append(
                "- " + git("log", "-1", "--format=%s", f"refs/tags/{version}")
            )
        sections.append(f"## {version} — {date}\n\n" + "\n".join(entries))
        previous = version

    return "# Changelog\n\n" + "\n\n".join(reversed(sections)) + "\n"


if __name__ == "__main__":
    Path("CHANGELOG.md").write_text(changelog(), encoding="utf-8")

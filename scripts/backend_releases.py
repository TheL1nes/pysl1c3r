import argparse
import sys
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field, TypeAdapter

__all__ = [
    "BackendRelease",
    "check_release",
    "current_revision",
    "tag_revision",
]

type Backend = Literal["prusa", "orca", "dragonfruit"]
type Revision = Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
type Status = Literal["current", "update", "ahead", "diverged"]
type ComparisonStatus = Literal["identical", "ahead", "behind", "diverged"]

ROOT = Path(__file__).resolve().parents[1]
REPOSITORIES: dict[Backend, str] = {
    "prusa": "prusa3d/PrusaSlicer",
    "orca": "SoftFever/OrcaSlicer",
    "dragonfruit": "Open-Resin-Alliance/DragonFruit",
}
STATUSES: dict[ComparisonStatus, Status] = {
    "identical": "current",
    "ahead": "update",
    "behind": "ahead",
    "diverged": "diverged",
}


class Release(BaseModel):
    tag_name: str = Field(min_length=1)
    draft: Literal[False]
    prerelease: Literal[False]


class Commit(BaseModel):
    sha: Revision


class Comparison(BaseModel):
    status: ComparisonStatus


class SourceRevision(BaseModel):
    revision: Revision


class BackendRelease(BaseModel):
    backend: Backend
    version: str
    current_revision: Revision
    latest_revision: Revision
    status: Status


def github(path: str) -> bytes:
    request = Request(
        f"https://api.github.com/repos/{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "pysl1c3r",
        },
    )
    with urlopen(request, timeout=30) as response:
        return response.read()


def current_revision(backend: Backend, root: Path = ROOT) -> str:
    if backend == "dragonfruit":
        return SourceRevision.model_validate_json(
            (root / "src/native/dragonfruit/core/SOURCES.json").read_bytes()
        ).revision
    return TypeAdapter(Revision).validate_python(
        (root / "src/native/core" / f"{backend}-revision.txt")
        .read_text()
        .strip()
    )


def tag_revision(backend: Backend, tag: str) -> str:
    return Commit.model_validate_json(
        github(f"{REPOSITORIES[backend]}/commits/{quote(tag, safe='')}")
    ).sha


def check_release(backend: Backend, root: Path = ROOT) -> BackendRelease:
    repository = REPOSITORIES[backend]
    current = current_revision(backend, root)
    release = Release.model_validate_json(
        github(f"{repository}/releases/latest")
    )
    latest = tag_revision(backend, release.tag_name)
    if current == latest:
        status: Status = "current"
    else:
        comparison = Comparison.model_validate_json(
            github(f"{repository}/compare/{current}...{latest}")
        )
        status = STATUSES[comparison.status]
    return BackendRelease(
        backend=backend,
        version=release.tag_name,
        current_revision=current,
        latest_revision=latest,
        status=status,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Check stable slicer releases."
    )
    parser.add_argument("backend", nargs="*", choices=REPOSITORIES)
    args = parser.parse_args()
    releases = [
        check_release(backend) for backend in args.backend or REPOSITORIES
    ]
    sys.stdout.write(
        TypeAdapter(list[BackendRelease]).dump_json(releases, indent=2).decode()
        + "\n"
    )

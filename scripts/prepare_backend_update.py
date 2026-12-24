import argparse
import subprocess
import sys
from pathlib import Path

from scripts.backend_releases import (
    REPOSITORIES,
    Backend,
    BackendRelease,
    check_release,
)
from scripts.dragonfruit_update import prepare_dragonfruit
from scripts.update_upstream_hashes import ROOT, plan_update

__all__ = ["prepare_backend_update"]


def prepare_backend_update(
    backend: Backend, root: Path = ROOT, *, renovate: bool = False
) -> BackendRelease:
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    expected_status = " M scripts/backend_versions.txt\n" if renovate else ""
    if status.stdout != expected_status:
        raise ValueError("Backend updates require a clean checkout")
    versions_path = root / "scripts/backend_versions.txt"
    versions_snapshot = versions_path.read_bytes() if renovate else None
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    release = check_release(backend, root)
    if renovate:
        previous = subprocess.run(
            ["git", "show", "HEAD:scripts/backend_versions.txt"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        current = (
            versions_snapshot.decode().splitlines() if versions_snapshot else []
        )
        expected = [
            f"{backend} {REPOSITORIES[backend]} {release.version} {line.split()[-1]}"
            if line.startswith(f"{backend} ")
            else line
            for line in previous
        ]
        if current != expected or current == previous:
            raise ValueError("Renovate backend version does not match upstream")
    if release.status == "current":
        return release
    if release.status != "update":
        raise ValueError(f"Upstream history is {release.status}: {backend}")
    if backend == "dragonfruit":
        directory = Path("src/native/dragonfruit")
        changes = {
            directory / path: content
            for path, content in prepare_dragonfruit(
                root / directory, release
            ).items()
        }
    else:
        changes = {
            Path(path): content.encode()
            for path, content in plan_update(
                root, backend, release.current_revision, release.latest_revision
            ).items()
        }
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    current_head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    if (
        status.stdout != expected_status
        or current_head != head
        or (renovate and versions_path.read_bytes() != versions_snapshot)
    ):
        raise ValueError("Checkout changed while preparing the backend update")
    for path, content in changes.items():
        target = root / path
        if content is None:
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    return release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Prepare a stable backend update."
    )
    parser.add_argument("backend", choices=("prusa", "orca", "dragonfruit"))
    args = parser.parse_args()
    release = prepare_backend_update(args.backend)
    sys.stdout.write(release.model_dump_json(indent=2) + "\n")

import argparse
from pathlib import Path

from scripts.backend_releases import (
    REPOSITORIES,
    Backend,
    current_revision,
    tag_revision,
)
from scripts.update_upstream_hashes import ROOT

__all__ = ["verify_backend_update"]


def verify_backend_update(backend: Backend, root: Path = ROOT) -> None:
    lines = (root / "scripts/backend_versions.txt").read_text().splitlines()
    entries = [line.split() for line in lines if line.startswith(f"{backend} ")]
    if len(entries) != 1 or len(entries[0]) != 4:
        raise ValueError(f"Invalid backend version: {backend}")
    _, repository, version, regenerated = entries[0]
    if repository != REPOSITORIES[backend] or version != regenerated:
        raise ValueError(f"Backend update was not fully regenerated: {backend}")
    if current_revision(backend, root) != tag_revision(backend, version):
        raise ValueError(
            f"Backend revision does not match its release: {backend}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify a backend update.")
    parser.add_argument("backend", choices=("prusa", "orca", "dragonfruit"))
    args = parser.parse_args()
    verify_backend_update(args.backend)

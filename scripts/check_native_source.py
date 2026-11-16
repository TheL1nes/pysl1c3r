import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

__all__ = ["check_native_source"]

ROOT = Path(__file__).resolve().parents[1]
type Backend = Literal["prusa", "orca"]
PATCHES: dict[Backend, tuple[str, ...]] = {
    "prusa": (
        "prusa.patch",
        "prusa-step.patch",
        "prusa-stl-detection.patch",
        "prusa-orca-gcode.patch",
        "prusa-debug-ply.patch",
        "prusa-branching-random.patch",
    ),
    "orca": (
        "orca.patch",
        "orca-headless.patch",
        "orca-no-gui-uv.patch",
        "orca-plate.patch",
        "orca-orient.patch",
        "orca-stl-detection.patch",
        "orca-exclusion.patch",
    ),
}


def git(
    source: Path,
    *args: str,
    env: dict[str, str] | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", f"safe.directory={source}", "-C", str(source), *args],
        env=env,
        text=True,
        capture_output=True,
        check=check,
    )


def check_native_source(
    source: Path, revision: str, patches: tuple[Path, ...]
) -> None:
    source = source.resolve(strict=True)
    if git(source, "rev-parse", "--verify", "HEAD").stdout.strip() != revision:
        raise ValueError(f"Unexpected source revision: {source}")
    objects = Path(
        git(source, "rev-parse", "--git-path", "objects").stdout.strip()
    )
    if not objects.is_absolute():
        objects = source / objects
    with TemporaryDirectory(prefix="slicer-source-check-") as directory:
        temporary = Path(directory)
        (temporary / "objects").mkdir()
        env = os.environ | {
            "GIT_INDEX_FILE": str(temporary / "index"),
            "GIT_OBJECT_DIRECTORY": str(temporary / "objects"),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(objects.resolve()),
        }
        git(source, "read-tree", "HEAD", env=env)
        for patch in patches:
            patch = patch.resolve(strict=True)
            reverse = git(
                source, "apply", "--reverse", "--check", str(patch), check=False
            )
            if reverse.returncode == 0:
                applied = git(
                    source,
                    "apply",
                    "--cached",
                    "--whitespace=nowarn",
                    str(patch),
                    env=env,
                    check=False,
                )
                if applied.returncode != 0:
                    raise ValueError(
                        f"Cannot reconstruct source patch: {patch.name}"
                    )
            elif (
                git(
                    source, "apply", "--check", str(patch), check=False
                ).returncode
                != 0
            ):
                raise ValueError(f"Conflicting source patch: {patch.name}")
        changed = git(
            source, "diff", "--no-ext-diff", "--name-only", "-z", env=env
        ).stdout
        untracked = git(source, "ls-files", "--others", "-z", env=env).stdout
        unexpected = [
            path for path in (changed + untracked).split("\0") if path
        ]
        if unexpected:
            raise ValueError(
                "Unexpected source files: " + ", ".join(unexpected)
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=PATCHES)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    backend: Backend = args.backend
    patch_dir = ROOT / "src/native/core"
    names = PATCHES[backend]
    if backend == "prusa" and sys.platform == "darwin":
        names += ("macos-shared-deps.patch",)
    try:
        check_native_source(
            args.source,
            (patch_dir / f"{backend}-revision.txt").read_text().strip(),
            tuple(patch_dir / name for name in names),
        )
    except ValueError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

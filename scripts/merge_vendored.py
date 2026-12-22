import subprocess
from pathlib import Path

__all__ = ["merge_vendored"]


def rust_paths(root: Path) -> set[Path]:
    paths: set[Path] = set()
    for candidate in root.rglob("*"):
        if candidate.is_symlink():
            raise ValueError(f"Symbolic links are not supported: {candidate}")
        if candidate.is_file() and candidate.suffix in {".rs", ".toml"}:
            paths.add(candidate.relative_to(root))
    if not paths:
        raise ValueError(f"No Rust source files found: {root}")
    return paths


def merge_existing(
    old: Path, new: Path, local: Path, path: Path
) -> tuple[bool, bytes | None]:
    old_content = old.read_bytes()
    local_content = local.read_bytes()
    if not new.exists():
        if local_content != old_content:
            raise ValueError(
                f"Upstream removed a locally modified file: {path}"
            )
        return True, None
    new_content = new.read_bytes()
    if new_content == old_content:
        return False, None
    if local_content == old_content:
        return True, new_content
    merged = subprocess.run(
        ["git", "merge-file", "--stdout", str(local), str(old), str(new)],
        capture_output=True,
        check=False,
    )
    if merged.returncode:
        raise ValueError(
            f"Upstream update conflicts with local changes: {path}"
        )
    return merged.stdout != local_content, merged.stdout


def merge_vendored(
    previous: Path, upstream: Path, vendored: Path
) -> dict[Path, bytes | None]:
    """Plan a three-way update of vendored Rust sources without writing files."""
    if not all(
        root.is_dir() and not root.is_symlink()
        for root in (previous, upstream, vendored)
    ):
        raise ValueError(
            "All three source directories must exist and not be symbolic links"
        )
    paths = rust_paths(previous) | rust_paths(upstream)
    changes: dict[Path, bytes | None] = {}
    for path in sorted(paths):
        old = previous / path
        new = upstream / path
        local = vendored / path
        if any(
            (root.joinpath(*path.parts[:index])).is_symlink()
            for root in (previous, upstream, vendored)
            for index in range(len(path.parts) + 1)
        ):
            raise ValueError(f"Symbolic links are not supported: {path}")
        if old.exists() and not local.exists():
            continue
        if not old.exists():
            if local.exists() and local.read_bytes() != new.read_bytes():
                raise ValueError(
                    f"Vendored file conflicts with new upstream file: {path}"
                )
            if not local.exists():
                if not local.parent.is_dir() and not (
                    path.parts[0] == "src" and (vendored / "src").is_dir()
                ):
                    raise ValueError(
                        f"New upstream directory requires review: {path}"
                    )
                changes[path] = new.read_bytes()
            continue
        changed, content = merge_existing(old, new, local, path)
        if changed:
            changes[path] = content
    return changes

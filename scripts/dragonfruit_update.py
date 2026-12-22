import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import JsonValue, TypeAdapter

from scripts.backend_releases import BackendRelease, Revision, SourceRevision
from scripts.merge_vendored import merge_vendored

__all__ = ["checkout_dragonfruit", "plan_dragonfruit", "prepare_dragonfruit"]

REPOSITORY = "https://github.com/Open-Resin-Alliance/DragonFruit.git"
PLUGINS = {
    "anycubic": "https://github.com/Open-Resin-Alliance/df-plugin-anycubic.git",
    "ctb": "https://github.com/Open-Resin-Alliance/df-plugin-ctb.git",
    "elegoo": "https://github.com/Open-Resin-Alliance/df-plugin-elegoo.git",
    "lumen": "https://github.com/Open-Resin-Alliance/LumenFormat.git",
}

DIRECTORIES: tuple[tuple[str, str], ...] = (
    ("rust/dragonfruit-slicing-engine", "core/dragonfruit-slicing-engine"),
    ("rust/dragonfruit-islands", "core/dragonfruit-islands"),
    ("plugins/lumen/rust/lumen", "core/lumen"),
    ("plugins/anycubic/slicing/rust", "plugins/anycubic/slicing/rust"),
    ("plugins/athena/slicing/rust", "plugins/athena/slicing/rust"),
    ("plugins/ctb/slicing/rust", "plugins/ctb/slicing/rust"),
    ("plugins/elegoo/slicing/rust", "plugins/elegoo/slicing/rust"),
    ("plugins/lumen/slicing/rust", "plugins/lumen/slicing/rust"),
)


def git(directory: Path, *arguments: str) -> str:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }
    env.update(
        {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    result = subprocess.run(
        [
            "git",
            "-C",
            str(directory),
            "-c",
            "core.hooksPath=" + os.devnull,
            *arguments,
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
        timeout=300,
    )
    return result.stdout.strip()


def checkout_repository(
    directory: Path, repository: str, revision: str, paths: tuple[str, ...]
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    if directory.is_symlink() or any(directory.iterdir()):
        raise ValueError(f"Checkout directory must be empty: {directory}")
    git(directory, "init", "--quiet")
    git(directory, "remote", "add", "origin", repository)
    git(directory, "sparse-checkout", "init", "--cone")
    git(directory, "sparse-checkout", "set", *paths)
    git(
        directory,
        "fetch",
        "--depth=1",
        "--filter=blob:none",
        "origin",
        revision,
    )
    git(directory, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    if git(directory, "rev-parse", "HEAD") != revision:
        raise ValueError(f"Incorrect upstream revision in {directory}")


def checkout_dragonfruit(revision: str, directory: Path) -> dict[str, str]:
    """Fetch the pinned sources and the exact plugin commits from their tree."""
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("The upstream revision must be a full Git commit hash")
    checkout_repository(
        directory,
        REPOSITORY,
        revision,
        (
            "rust/dragonfruit-slicing-engine",
            "rust/dragonfruit-islands",
            "rust/dragonfruit-cli/src",
            "plugins/athena",
        ),
    )
    plugins: dict[str, str] = {}
    for name, repository in PLUGINS.items():
        path = f"plugins/{name}"
        entry = git(directory, "ls-tree", "HEAD", "--", path)
        match = re.fullmatch(r"160000 commit ([0-9a-f]{40})\t" + path, entry)
        if match is None:
            raise ValueError(f"Missing upstream plugin commit: {path}")
        plugin = directory / path
        if plugin.parent.is_symlink():
            raise ValueError(
                f"Symbolic links are not supported: {plugin.parent}"
            )
        paths = (
            ("rust/lumen", "slicing/rust")
            if name == "lumen"
            else ("slicing/rust",)
        )
        checkout_repository(plugin, repository, match[1], paths)
        plugins[name] = match[1]
    return plugins


def plan_dragonfruit(
    previous: Path, upstream: Path, vendored: Path
) -> dict[Path, bytes | None]:
    """Plan an update from complete, verified upstream checkouts."""
    io = Path("rust/dragonfruit-cli/src/io.rs")
    if any(
        root.joinpath(*io.parts[:index]).is_symlink()
        for root in (previous, upstream)
        for index in range(len(io.parts) + 1)
    ):
        raise ValueError("Symbolic links are not supported for extracted I/O")
    if (previous / io).read_bytes() != (upstream / io).read_bytes():
        raise ValueError(
            "Dragonfruit's extracted I/O changed and requires review"
        )
    changes: dict[Path, bytes | None] = {}
    for source, destination in DIRECTORIES:
        target = Path(destination)
        for path, content in merge_vendored(
            previous / source, upstream / source, vendored / target
        ).items():
            changes[target / path] = content
    return changes


def prepare_dragonfruit(
    vendored: Path, release: BackendRelease
) -> dict[Path, bytes | None]:
    """Prepare source and provenance changes without modifying the checkout."""
    if release.backend != "dragonfruit" or release.status != "update":
        raise ValueError("A verified newer Dragonfruit release is required")
    new_revision = release.latest_revision
    metadata_path = vendored / "core/SOURCES.json"
    original = metadata_path.read_bytes()
    metadata = TypeAdapter(dict[str, JsonValue]).validate_json(original)
    previous_revision = SourceRevision.model_validate(metadata).revision
    previous_plugins = TypeAdapter(dict[str, Revision]).validate_python(
        metadata.get("submodules")
    )
    if metadata.get("repository") != REPOSITORY.removesuffix(".git"):
        raise ValueError("Unexpected Dragonfruit source repository")
    if previous_revision != release.current_revision:
        raise ValueError(
            "Pinned Dragonfruit revision changed during preparation"
        )
    if previous_revision == new_revision:
        raise ValueError("The upstream revision is already pinned")
    with TemporaryDirectory(prefix="pysl1c3r-dragonfruit-") as temporary:
        previous = Path(temporary) / "previous"
        upstream = Path(temporary) / "upstream"
        if (
            checkout_dragonfruit(previous_revision, previous)
            != previous_plugins
        ):
            raise ValueError("Pinned Dragonfruit plugin revisions do not match")
        plugins = checkout_dragonfruit(new_revision, upstream)
        changes = plan_dragonfruit(previous, upstream, vendored)
        if metadata_path.read_bytes() != original:
            raise ValueError(
                "Dragonfruit source metadata changed during preparation"
            )
        metadata["revision"] = new_revision
        metadata["submodules"] = TypeAdapter(JsonValue).validate_python(plugins)
        changes[Path("core/SOURCES.json")] = (
            TypeAdapter(dict[str, JsonValue]).dump_json(metadata, indent=2)
            + b"\n"
        )
        return changes

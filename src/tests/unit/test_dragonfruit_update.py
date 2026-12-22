import json
from pathlib import Path
from shutil import copytree

import pytest

from scripts.backend_releases import BackendRelease
from scripts.dragonfruit_update import (
    DIRECTORIES,
    PLUGINS,
    REPOSITORY,
    checkout_dragonfruit,
    checkout_repository,
    plan_dragonfruit,
    prepare_dragonfruit,
)

__all__: list[str] = []


def test_checkout_dragonfruit_uses_pinned_plugin_commits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    calls: list[tuple[Path, str, str, tuple[str, ...]]] = []

    def checkout(
        directory: Path, repository: str, revision: str, paths: tuple[str, ...]
    ) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        calls.append((directory, repository, revision, paths))

    def tree(directory: Path, *arguments: str) -> str:
        path = arguments[-1]
        return f"160000 commit {'b' * 40}\t{path}"

    monkeypatch.setattr(
        "scripts.dragonfruit_update.checkout_repository", checkout
    )
    monkeypatch.setattr("scripts.dragonfruit_update.git", tree)

    # when
    result = checkout_dragonfruit("a" * 40, tmp_path / "source")

    # then
    assert result == dict.fromkeys(PLUGINS, "b" * 40)
    assert calls[0][2] == "a" * 40
    assert [call[1] for call in calls[1:]] == list(PLUGINS.values())
    assert all(call[2] == "b" * 40 for call in calls[1:])
    with pytest.raises(ValueError, match="full Git commit"):
        checkout_dragonfruit("main", tmp_path / "bad")
    monkeypatch.setattr("scripts.dragonfruit_update.git", lambda *args: "")
    with pytest.raises(ValueError, match="Missing upstream plugin commit"):
        checkout_dragonfruit("a" * 40, tmp_path / "missing")


def test_checkout_repository_rejects_existing_files_and_wrong_revision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    occupied = tmp_path / "occupied"
    occupied.mkdir()
    (occupied / "existing").write_text("keep")

    # when and then
    with pytest.raises(ValueError, match="must be empty"):
        checkout_repository(occupied, "https://example.com", "a" * 40, ())
    assert (occupied / "existing").read_text() == "keep"
    monkeypatch.setattr(
        "scripts.dragonfruit_update.git", lambda *args: "b" * 40
    )
    with pytest.raises(ValueError, match="Incorrect upstream revision"):
        checkout_repository(
            tmp_path / "wrong", "https://example.com", "a" * 40, ()
        )


@pytest.fixture
def checkouts(tmp_path: Path) -> tuple[Path, Path, Path]:
    previous, upstream, vendored = (
        tmp_path / "previous",
        tmp_path / "upstream",
        tmp_path / "vendored",
    )
    for source, target in DIRECTORIES:
        for root, relative in (
            (previous, source),
            (upstream, source),
            (vendored, target),
        ):
            directory = root / relative
            directory.mkdir(parents=True)
            (directory / "Cargo.toml").write_text('version = "1"\n')
    for root in (previous, upstream):
        io = root / "rust/dragonfruit-cli/src/io.rs"
        io.parent.mkdir(parents=True)
        io.write_text("original I/O\n")
    return previous, upstream, vendored


def test_plan_dragonfruit_merges_all_vendored_sources(
    checkouts: tuple[Path, Path, Path],
) -> None:
    # given
    previous, upstream, vendored = checkouts
    for source, _ in DIRECTORIES:
        (upstream / source / "Cargo.toml").write_text('version = "2"\n')

    # when
    changes = plan_dragonfruit(previous, upstream, vendored)

    # then
    assert changes == {
        Path(target) / "Cargo.toml": b'version = "2"\n'
        for _, target in DIRECTORIES
    }
    assert all(
        (vendored / target / "Cargo.toml").read_text() == 'version = "1"\n'
        for _, target in DIRECTORIES
    )


def test_plan_dragonfruit_requires_review_for_changed_extracted_io(
    checkouts: tuple[Path, Path, Path],
) -> None:
    # given
    previous, upstream, vendored = checkouts
    (upstream / "rust/dragonfruit-cli/src/io.rs").write_text("changed I/O\n")

    # when and then
    with pytest.raises(ValueError, match="extracted I/O changed"):
        plan_dragonfruit(previous, upstream, vendored)


def test_plan_dragonfruit_rejects_missing_plugin_and_io_symlink(
    checkouts: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    previous, upstream, vendored = checkouts
    (upstream / DIRECTORIES[-1][0] / "Cargo.toml").unlink()

    # when and then
    with pytest.raises(ValueError, match="No Rust source files found"):
        plan_dragonfruit(previous, upstream, vendored)
    monkeypatch.setattr(
        Path,
        "is_symlink",
        lambda path: path == upstream / "rust/dragonfruit-cli/src/io.rs",
    )
    with pytest.raises(ValueError, match="Symbolic links"):
        plan_dragonfruit(previous, upstream, vendored)


def test_prepare_dragonfruit_keeps_source_and_pins_together(
    checkouts: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    previous, upstream, vendored = checkouts
    old_plugins = dict.fromkeys(PLUGINS, "c" * 40)
    new_plugins = dict.fromkeys(PLUGINS, "d" * 40)
    metadata_path = vendored / "core/SOURCES.json"
    original = json.dumps(
        {
            "repository": REPOSITORY.removesuffix(".git"),
            "revision": "a" * 40,
            "submodules": old_plugins,
            "adaptations": ["Keep local modifications"],
        }
    ).encode()
    metadata_path.write_bytes(original)
    release = BackendRelease(
        backend="dragonfruit",
        version="v2.0.0",
        current_revision="a" * 40,
        latest_revision="b" * 40,
        status="update",
    )
    (upstream / DIRECTORIES[0][0] / "Cargo.toml").write_text('version = "2"\n')

    def checkout(revision: str, directory: Path) -> dict[str, str]:
        copytree(previous if revision == "a" * 40 else upstream, directory)
        return old_plugins if revision == "a" * 40 else new_plugins

    monkeypatch.setattr(
        "scripts.dragonfruit_update.checkout_dragonfruit", checkout
    )

    # when
    changes = prepare_dragonfruit(vendored, release)

    # then
    assert changes[Path("core/dragonfruit-slicing-engine/Cargo.toml")] == (
        b'version = "2"\n'
    )
    new_metadata = changes[Path("core/SOURCES.json")]
    assert new_metadata is not None
    saved = json.loads(new_metadata)
    assert saved["revision"] == "b" * 40
    assert saved["submodules"] == new_plugins
    assert saved["adaptations"] == ["Keep local modifications"]
    assert metadata_path.read_bytes() == original
    assert (
        vendored / "core/dragonfruit-slicing-engine/Cargo.toml"
    ).read_text() == ('version = "1"\n')
    with pytest.raises(ValueError, match="already pinned"):
        prepare_dragonfruit(
            vendored, release.model_copy(update={"latest_revision": "a" * 40})
        )
    with pytest.raises(ValueError, match="verified newer"):
        prepare_dragonfruit(
            vendored, release.model_copy(update={"status": "diverged"})
        )
    with pytest.raises(ValueError, match="revision changed"):
        prepare_dragonfruit(
            vendored, release.model_copy(update={"current_revision": "f" * 40})
        )
    old_plugins["ctb"] = "e" * 40
    with pytest.raises(ValueError, match="plugin revisions do not match"):
        prepare_dragonfruit(vendored, release)
    old_plugins["ctb"] = "c" * 40

    def checkout_during_change(
        revision: str, directory: Path
    ) -> dict[str, str]:
        result = checkout(revision, directory)
        if revision == "b" * 40:
            metadata_path.write_bytes(original + b" ")
        return result

    monkeypatch.setattr(
        "scripts.dragonfruit_update.checkout_dragonfruit",
        checkout_during_change,
    )
    with pytest.raises(ValueError, match="metadata changed during preparation"):
        prepare_dragonfruit(vendored, release)

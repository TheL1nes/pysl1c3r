from pathlib import Path

import pytest

from scripts.merge_vendored import merge_vendored

__all__: list[str] = []


@pytest.fixture
def trees(tmp_path: Path) -> tuple[Path, Path, Path]:
    roots = (tmp_path / "old", tmp_path / "new", tmp_path / "local")
    for root in roots:
        (root / "src").mkdir(parents=True)
    return roots


def test_merge_vendored_preserves_local_changes(
    trees: tuple[Path, Path, Path],
) -> None:
    # given
    old, new, local = trees
    lines = [f"line {number}\n" for number in range(30)]
    (old / "src/lib.rs").write_text("".join(lines))
    upstream = lines.copy()
    upstream[2] = "upstream change\n"
    (new / "src/lib.rs").write_text("".join(upstream))
    adapted = lines.copy()
    adapted[25] = "local adaptation\n"
    (local / "src/lib.rs").write_text("".join(adapted))
    (new / "src/added.rs").write_text("new source\n")
    (old / "src/requiredCrates.toml").write_text('crate = "1"\n')
    (local / "src/requiredCrates.toml").write_text('crate = "1"\n')
    (new / "src/requiredCrates.toml").write_text('crate = "2"\n')
    (old / "src/removed.rs").write_text("old source\n")
    (local / "src/removed.rs").write_text("old source\n")
    (old / "src/unused.rs").write_text("unused\n")
    (new / "src/unused.rs").write_text("changed but not vendored\n")
    (local / "src/local.rs").write_text("local only\n")

    # when
    changes = merge_vendored(old, new, local)

    # then
    assert set(changes) == {
        Path("src/lib.rs"),
        Path("src/added.rs"),
        Path("src/removed.rs"),
        Path("src/requiredCrates.toml"),
    }
    assert changes[Path("src/added.rs")] == b"new source\n"
    assert changes[Path("src/removed.rs")] is None
    assert changes[Path("src/requiredCrates.toml")] == b'crate = "2"\n'
    merged = changes[Path("src/lib.rs")]
    assert merged is not None
    assert b"upstream change\n" in merged
    assert b"local adaptation\n" in merged
    assert (local / "src/lib.rs").read_text() == "".join(adapted)


@pytest.mark.parametrize("removed", [False, True])
def test_merge_vendored_rejects_conflicts_without_writing(
    trees: tuple[Path, Path, Path], removed: bool
) -> None:
    # given
    old, new, local = trees
    (old / "src/lib.rs").write_text("original\n")
    (local / "src/lib.rs").write_text("local\n")
    (new / "Cargo.toml").write_text("[package]\n")
    if not removed:
        (new / "src/lib.rs").write_text("upstream\n")

    # when and then
    with pytest.raises(ValueError, match=r"locally modified|conflicts"):
        merge_vendored(old, new, local)
    assert (local / "src/lib.rs").read_text() == "local\n"
    assert not (local / "Cargo.toml").exists()


def test_merge_vendored_rejects_unexpected_sources(
    trees: tuple[Path, Path, Path],
) -> None:
    # given
    old, new, local = trees
    (old / "src/lib.rs").write_text("source\n")
    (new / "src/lib.rs").write_text("source\n")
    (local / "src/lib.rs").write_text("source\n")
    (new / "src/addition.rs").write_text("upstream\n")
    (local / "src/addition.rs").write_text("different local file\n")

    # when and then
    with pytest.raises(ValueError, match="conflicts with new upstream file"):
        merge_vendored(old, new, local)
    (local / "src/addition.rs").unlink()
    (new / "src/addition.rs").unlink()
    (new / "src/newdir").mkdir()
    (new / "src/newdir/addition.rs").write_text("new\n")
    assert (
        merge_vendored(old, new, local)[Path("src/newdir/addition.rs")]
        == b"new\n"
    )
    (new / "tests").mkdir()
    (new / "tests/example.rs").write_text("test\n")
    with pytest.raises(ValueError, match="requires review"):
        merge_vendored(old, new, local)


def test_merge_vendored_rejects_symlinks_and_missing_directories(
    trees: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    old, new, local = trees
    for root in trees:
        (root / "src/lib.rs").write_text("source\n")
    (new / "src/link.rs").write_text("source\n")
    monkeypatch.setattr(
        Path, "is_symlink", lambda path: path == new / "src/link.rs"
    )

    # when and then
    with pytest.raises(ValueError, match="Symbolic links"):
        merge_vendored(old, new, local)
    (new / "src/link.rs").unlink()
    monkeypatch.setattr(
        Path, "is_symlink", lambda path: path == local / "src/lib.rs"
    )
    with pytest.raises(ValueError, match="Symbolic links"):
        merge_vendored(old, new, local)
    with pytest.raises(ValueError, match="source directories must exist"):
        merge_vendored(old, new, local / "missing")

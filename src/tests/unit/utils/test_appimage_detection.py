from pathlib import Path

from slicer_engine.utils import is_appimage

ELF_HEADER = b"\x7fELF\x02\x01\x01\x00"


def write(path: Path, head: bytes) -> Path:
    path.write_bytes(head + b"\x00" * 64)
    return path


def test_detected_by_suffix_without_reading_the_file(tmp_path: Path):
    assert is_appimage(tmp_path / "missing.AppImage")


def test_detected_by_magic_when_renamed(tmp_path: Path):
    """A renamed AppImage still needs the no-FUSE fallback."""
    assert is_appimage(write(tmp_path / "orca", ELF_HEADER + b"AI\x02"))


def test_detects_type_1_magic(tmp_path: Path):
    assert is_appimage(write(tmp_path / "old", ELF_HEADER + b"AI\x01"))


def test_plain_elf_is_not_an_appimage(tmp_path: Path):
    assert not is_appimage(
        write(tmp_path / "prusa-slicer", ELF_HEADER + b"\x00\x00\x00")
    )


def test_missing_file_without_suffix_is_not_an_appimage(tmp_path: Path):
    assert not is_appimage(tmp_path / "nope")

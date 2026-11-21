from pathlib import PurePosixPath
from zipfile import ZipFile

__all__ = ["validate_3mf_archive"]

ARCHIVE_ENTRY_LIMIT = 10_000
ARCHIVE_UNCOMPRESSED_SIZE_LIMIT = 2 * 1024 * 1024 * 1024


def validate_3mf_archive(archive: ZipFile) -> None:
    entries = archive.infolist()
    if len(entries) > ARCHIVE_ENTRY_LIMIT:
        raise ValueError("3MF archive contains too many entries")
    if (
        sum(entry.file_size for entry in entries)
        > ARCHIVE_UNCOMPRESSED_SIZE_LIMIT
    ):
        raise ValueError("3MF archive exceeds uncompressed size limit")
    names = [entry.filename for entry in entries]
    if len(names) != len(set(names)):
        raise ValueError("3MF archive contains duplicate paths")
    for name in names:
        parts = PurePosixPath(name)
        if parts.is_absolute() or ".." in parts.parts or "\\" in name:
            raise ValueError(f"Unsafe 3MF archive path: {name}")

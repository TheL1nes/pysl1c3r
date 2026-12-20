import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

__all__ = ["pack_occt_sources"]


def pack_occt_sources(source_directory: Path, output: Path) -> None:
    with (
        TemporaryDirectory() as temporary_directory,
        zipfile.ZipFile(source_directory / "V7_6_1.zip") as prusa,
        zipfile.ZipFile(source_directory / "V8_0_1.zip") as orca,
        tarfile.open(
            source_directory / "opencascade_7.6.3+dfsg1.orig.tar.xz", "r:xz"
        ) as debian,
    ):
        temporary = Path(temporary_directory)
        debian.extractall(temporary, filter="data")
        entries: list[
            tuple[str, str, Path | tuple[zipfile.ZipFile, zipfile.ZipInfo]]
        ] = []
        for archive in (prusa, orca):
            for entry in archive.infolist():
                name = entry.filename.rstrip("/")
                relative = name.partition("/")[2]
                entries.append((relative, name, (archive, entry)))
        debian_root = temporary / "occt-V7_6_3"
        entries.append(("", "occt-V7_6_3", debian_root))
        for path in debian_root.rglob("*"):
            relative = path.relative_to(debian_root).as_posix()
            entries.append((relative, f"occt-V7_6_3/{relative}", path))

        seen: dict[tuple[int, bytes], str] = {}
        with tarfile.open(output, "w:xz", preset=6) as result:
            for _, name, source in sorted(
                entries, key=lambda entry: (entry[0], entry[1])
            ):
                info = tarfile.TarInfo(name)
                if isinstance(source, Path):
                    info.mode = source.lstat().st_mode & 0o777
                    if source.is_symlink():
                        info.type = tarfile.SYMTYPE
                        info.linkname = source.readlink().as_posix()
                        result.addfile(info)
                        continue
                    directory = source.is_dir()
                    data = b"" if directory else source.read_bytes()
                else:
                    archive, entry = source
                    directory = entry.is_dir()
                    info.mode = (entry.external_attr >> 16) & 0o777 or (
                        0o755 if directory else 0o644
                    )
                    data = b"" if directory else archive.read(entry)
                if directory:
                    info.type = tarfile.DIRTYPE
                    result.addfile(info)
                    continue
                key = (info.mode, hashlib.sha256(data).digest())
                if key in seen:
                    info.type = tarfile.LNKTYPE
                    info.linkname = seen[key]
                    result.addfile(info)
                else:
                    seen[key] = name
                    info.size = len(data)
                    result.addfile(info, io.BytesIO(data))


if __name__ == "__main__":
    pack_occt_sources(Path(sys.argv[1]), Path(sys.argv[2]))

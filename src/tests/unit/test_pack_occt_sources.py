import io
import tarfile
import zipfile
from pathlib import Path

from scripts.pack_occt_sources import pack_occt_sources

__all__: list[str] = []


def test_pack_occt_sources_preserves_files_and_deduplicates(
    tmp_path: Path,
) -> None:
    # given
    for version in ("7_6_1", "8_0_1"):
        with zipfile.ZipFile(tmp_path / f"V{version}.zip", "w") as archive:
            archive.writestr(f"OCCT-{version}/src/shared.txt", "same contents")
            archive.writestr(f"OCCT-{version}/src/version.txt", version)
    debian = tmp_path / "opencascade_7.6.3+dfsg1.orig.tar.xz"
    with tarfile.open(debian, "w:xz") as archive:
        data = b"same contents"
        entry = tarfile.TarInfo("occt-V7_6_3/src/shared.txt")
        entry.mode = 0o600
        entry.size = len(data)
        archive.addfile(entry, io.BytesIO(data))

    # when
    output = tmp_path / "sources.tar.xz"
    pack_occt_sources(tmp_path, output)

    # then
    with tarfile.open(output, "r:xz") as archive:
        shared = [
            archive.getmember(f"OCCT-{version}/src/shared.txt")
            for version in ("7_6_1", "8_0_1")
        ]
        assert shared[1].islnk()
        for member in shared:
            content = archive.extractfile(member)
            assert content is not None
            assert content.read() == b"same contents"
        entry = archive.getmember("occt-V7_6_3/src/shared.txt")
        content = archive.extractfile(entry)
        assert content is not None
        assert content.read() == b"same contents"

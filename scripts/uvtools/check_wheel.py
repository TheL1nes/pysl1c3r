import argparse
import os
import struct
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pydantic import ValidationError

from slicer_engine.engines.uvtools import (
    InvalidArchiveError,
    UnrecognizedArchiveError,
    UnsupportedArchiveError,
    convert,
    diagnostics,
    metadata,
    preview_layers,
    remove_empty_layers,
    thumbnails,
)
from slicer_engine.schemas.engines.uvtools import (
    ArchiveConversion,
    ArchiveDiagnostics,
    ArchiveIssueType,
    ArchiveMetadata,
    ArchiveRepair,
    ArchiveThumbnail,
)

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("archive", type=Path)
parser.add_argument("ctb", type=Path)
args = parser.parse_args()
original = args.archive.read_bytes()
ctb_original = args.ctb.read_bytes()
report = diagnostics(args.archive)
assert isinstance(report, ArchiveDiagnostics)
assert any(
    issue.type == ArchiveIssueType.ISLAND
    and issue.first_layer == issue.last_layer == 35
    and (issue.x, issue.y, issue.width, issue.height, issue.pixels)
    == (25, 25, 14, 14, 196)
    for issue in report.issues
)
info = metadata(args.archive, full=True)
assert isinstance(info, ArchiveMetadata)
assert info.layers == 45 and info.seconds > 0
assert info.image_volume_ml is not None and info.image_volume_ml > 0
assert (
    info.stored_seconds is not None
    and abs(info.stored_seconds - 750.000001) < 1e-9
)
assert (
    info.stored_milliliters is not None
    and abs(info.stored_milliliters - 0.194062) < 1e-9
)
assert info.seconds != info.stored_seconds
images = preview_layers(args.archive, first=0, end=2)
assert len(images) == 2 and all(
    image.startswith(b"\x89PNG\r\n\x1a\n") for image in images
)
middle = preview_layers(args.archive, first=20, end=22)
assert middle == [
    preview_layers(args.archive, first=index, end=index + 1)[0]
    for index in (20, 21)
]
assert preview_layers(args.archive, first=45, end=45) == []
try:
    preview_layers(args.archive, first=2, end=1)
except ValueError:
    pass
else:
    raise AssertionError("Reversed layer range was accepted")
try:
    preview_layers(args.archive, first=-1, end=1)
except ValidationError:
    pass
else:
    raise AssertionError("Negative layer was accepted")
try:
    preview_layers(args.archive, first=44, end=46)
except IndexError:
    pass
else:
    raise AssertionError("Out-of-range layer was accepted")
for image in thumbnails(args.archive):
    assert isinstance(image, ArchiveThumbnail)
    assert image.source == "unknown" and image.data.startswith(
        b"\x89PNG\r\n\x1a\n"
    )
ctb_info = metadata(args.ctb)
assert ctb_info.layers == 80
assert ctb_info.stored_seconds == 0 and ctb_info.stored_milliliters == 0
assert ctb_info.seconds != ctb_info.stored_seconds
assert preview_layers(args.ctb, first=79, end=80)[0].startswith(
    b"\x89PNG\r\n\x1a\n"
)
ctb_thumbnails = thumbnails(args.ctb)
assert ctb_thumbnails
assert all(
    image.source == "unknown" and image.data.startswith(b"\x89PNG\r\n\x1a\n")
    for image in ctb_thumbnails
)
assert args.archive.read_bytes() == original
assert args.ctb.read_bytes() == ctb_original
with TemporaryDirectory() as directory:
    if os.geteuid() != 0:
        inaccessible = Path(directory) / "inaccessible.sl1"
        inaccessible.write_bytes(original)
        inaccessible.chmod(0)
        try:
            try:
                metadata(inaccessible)
            except PermissionError:
                pass
            else:
                raise AssertionError("Unreadable archive was accepted")
        finally:
            inaccessible.chmod(0o600)

        readonly = Path(directory) / "readonly"
        readonly.mkdir(mode=0o500)
        try:
            try:
                convert(args.archive, output_file_path=readonly / "out.ctb")
            except PermissionError:
                pass
            else:
                raise AssertionError("Unwritable output directory was accepted")
        finally:
            readonly.chmod(0o700)

    ctb_data = bytearray(ctb_original)
    parameters_offset = struct.unpack_from("<I", ctb_data, 84)[0]
    struct.pack_into("<I", ctb_data, 76, 123456)
    struct.pack_into("<f", ctb_data, parameters_offset + 20, 3.5)
    ctb_path = Path(directory) / "stored.ctb"
    ctb_path.write_bytes(ctb_data)
    for full in (False, True):
        stored = metadata(ctb_path, full=full)
        assert stored.stored_seconds == 123456
        assert stored.stored_milliliters == 3.5
    assert ctb_path.read_bytes() == ctb_data
    struct.pack_into("<I", ctb_data, 88, 0)
    ctb_path.write_bytes(ctb_data)
    stored = metadata(ctb_path)
    assert stored.stored_seconds == 123456
    assert stored.stored_milliliters is None

    for variant in (
        "absent",
        "duplicate",
        "time_missing",
        "material_duplicate",
    ):
        variant_path = Path(directory) / f"{variant}.sl1"
        with (
            ZipFile(args.archive) as source,
            ZipFile(variant_path, "w") as target,
        ):
            for entry in source.infolist():
                data = source.read(entry)
                if entry.filename == "config.ini":
                    text = data.decode()
                    if variant in ("absent", "time_missing"):
                        removed_keys = (
                            ("printtime", "usedmaterial")
                            if variant == "absent"
                            else ("printtime",)
                        )
                        text = (
                            "\n".join(
                                line
                                for line in text.splitlines()
                                if not line.lower().startswith(removed_keys)
                            )
                            + "\n"
                        )
                    elif variant == "duplicate":
                        text += "\nprintTime = 123\nusedMaterial = 0.5\n"
                    else:
                        text += "\nusedMaterial = 0.5\n"
                    data = text.encode()
                target.writestr(entry, data)
        variant_original = variant_path.read_bytes()
        variant_info = metadata(variant_path)
        if variant == "material_duplicate":
            assert variant_info.stored_seconds == 750.000001
        else:
            assert variant_info.stored_seconds is None
        if variant == "time_missing":
            assert variant_info.stored_milliliters == 0.194062
        else:
            assert variant_info.stored_milliliters is None
        assert variant_path.read_bytes() == variant_original
    converted = Path(directory) / "converted.ctb"
    conversion = convert(args.archive, output_file_path=converted)
    assert isinstance(conversion, ArchiveConversion)
    assert conversion.output_file_path == converted and conversion.layers == 45
    assert (
        conversion.changed_layers,
        conversion.changed_pixels,
        conversion.max_difference,
        conversion.losses,
    ) == (45, 1679, 1, "unknown")
    assert metadata(converted).layers == 45
    assert args.archive.read_bytes() == original
    converted_original = converted.read_bytes()
    try:
        convert(args.archive, output_file_path=converted)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing destination was overwritten")
    assert converted.read_bytes() == converted_original
    link = Path(directory) / "link.ctb"
    link.symlink_to(Path(directory) / "absent.ctb")
    try:
        convert(args.archive, output_file_path=link)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Dangling symlink destination was accepted")
    assert link.is_symlink() and not (Path(directory) / "absent.ctb").exists()
    damaged = Path(directory) / "empty-layer.sl1"
    with ZipFile(args.archive) as source, ZipFile(damaged, "w") as target:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename.endswith("00022.png"):
                width, height = struct.unpack_from(">II", data, 16)
                header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
                pixels = zlib.compress((b"\0" * (width + 1)) * height)
                data = b"\x89PNG\r\n\x1a\n"
                for name, content in (
                    (b"IHDR", header),
                    (b"IDAT", pixels),
                    (b"IEND", b""),
                ):
                    data += struct.pack(">I", len(content)) + name + content
                    data += struct.pack(">I", zlib.crc32(name + content))
            target.writestr(entry, data)
    damaged_original = damaged.read_bytes()
    assert any(
        issue.type == ArchiveIssueType.EMPTY_LAYER
        and issue.first_layer <= 22 <= issue.last_layer
        for issue in diagnostics(damaged).issues
    )
    assert damaged.read_bytes() == damaged_original
    repaired = Path(directory) / "repaired.sl1"
    repair = remove_empty_layers(damaged, output_file_path=repaired)
    assert isinstance(repair, ArchiveRepair)
    assert (
        repair.output_file_path == repaired
        and repair.other_changes == "unknown"
    )
    assert (repair.layers_before, repair.layers_after) == (45, 44)
    assert repair.removed_layers == [22]
    assert repair.height_after_mm < repair.height_before_mm
    assert repair.seconds_before >= 0 and repair.seconds_after >= 0
    assert damaged.read_bytes() == damaged_original
    assert all(
        issue.type != ArchiveIssueType.EMPTY_LAYER
        for issue in diagnostics(repaired).issues
    )
    for before, after in ((0, 0), (21, 21), (23, 22), (44, 43)):
        assert preview_layers(
            damaged, first=before, end=before + 1
        ) == preview_layers(repaired, first=after, end=after + 1)
    repaired_original = repaired.read_bytes()
    try:
        remove_empty_layers(damaged, output_file_path=repaired)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing repair destination was overwritten")
    assert repaired.read_bytes() == repaired_original
    damaged_ctb = Path(directory) / "empty-layer.ctb"
    convert(damaged, output_file_path=damaged_ctb)
    damaged_ctb_original = damaged_ctb.read_bytes()
    repaired_ctb = Path(directory) / "repaired.ctb"
    ctb_repair = remove_empty_layers(damaged_ctb, output_file_path=repaired_ctb)
    assert (ctb_repair.layers_before, ctb_repair.layers_after) == (45, 44)
    assert ctb_repair.removed_layers == [22]
    assert damaged_ctb.read_bytes() == damaged_ctb_original
    assert all(
        issue.type != ArchiveIssueType.EMPTY_LAYER
        for issue in diagnostics(repaired_ctb).issues
    )
    unchanged = remove_empty_layers(
        args.archive, output_file_path=Path(directory) / "unchanged.sl1"
    )
    assert (unchanged.layers_before, unchanged.layers_after) == (45, 45)
    assert unchanged.removed_layers == []
    assert args.archive.read_bytes() == original
    empty = Path(directory) / "all-empty.sl1"
    with ZipFile(damaged) as source, ZipFile(empty, "w") as target:
        blank = source.read("native-estimate00022.png")
        for entry in source.infolist():
            data = (
                blank
                if entry.filename.startswith("native-estimate")
                and entry.filename.endswith(".png")
                else source.read(entry)
            )
            target.writestr(entry, data)
    empty_original = empty.read_bytes()
    all_empty = remove_empty_layers(
        empty, output_file_path=Path(directory) / "all-empty-repaired.sl1"
    )
    assert (all_empty.layers_before, all_empty.layers_after) == (45, 1)
    assert all_empty.removed_layers == list(range(1, 45))
    assert empty.read_bytes() == empty_original
    unrecognized = Path(directory) / "unrecognized.ctb"
    unrecognized.write_bytes(b"invalid")
    for operation in (
        "metadata",
        "preview",
        "thumbnails",
        "diagnostics",
        "conversion",
        "repair",
    ):
        try:
            if operation == "metadata":
                metadata(unrecognized)
            elif operation == "preview":
                preview_layers(unrecognized, first=0, end=1)
            elif operation == "thumbnails":
                thumbnails(unrecognized)
            elif operation == "diagnostics":
                diagnostics(unrecognized)
            elif operation == "conversion":
                convert(
                    unrecognized, output_file_path=Path(directory) / "out.sl1"
                )
            else:
                remove_empty_layers(
                    unrecognized, output_file_path=Path(directory) / "out.ctb"
                )
        except UnrecognizedArchiveError as error:
            assert str(unrecognized) in str(error)
        else:
            raise AssertionError(f"{operation} accepted unrecognized archive")
    assert unrecognized.read_bytes() == b"invalid"
    assert not (Path(directory) / "out.sl1").exists()
    assert not (Path(directory) / "out.ctb").exists()
    invalid = Path(directory) / "invalid.sl1"
    invalid.write_bytes(b"invalid")
    try:
        metadata(invalid)
    except InvalidArchiveError:
        pass
    else:
        raise AssertionError("Invalid archive was accepted")
    unsupported = Path(directory) / "unsupported.xyz"
    unsupported.write_bytes(b"invalid")
    try:
        metadata(unsupported)
    except UnsupportedArchiveError:
        pass
    else:
        raise AssertionError("Unsupported archive was accepted")
sys.stdout.write(
    "Installed UVTools API read SL1 and CTB metadata and previews\n"
)

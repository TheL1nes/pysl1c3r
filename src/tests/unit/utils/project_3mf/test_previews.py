from pathlib import Path
from zipfile import ZipFile

import pytest

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPreview,
    Project3MFPreviewFormat,
    Project3MFPreviewScope,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf.preview import (
    preview_path,
    read_3mf_preview,
    write_3mf_preview,
)

__all__: list[str] = []

FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"
MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)
RELATIONSHIP = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"


@pytest.mark.parametrize(
    "name", ["prusa-fdm-roundtrip.3mf", "bambu-auto-pa-line-dual.3mf"]
)
def test_write_project_preview(tmp_path: Path, name: str) -> None:
    # given
    source = FIXTURES / name
    existing = inspect_3mf_structure(source)
    image = tmp_path / "preview.png"
    image.write_bytes(read_3mf_preview(existing, existing.previews[0]))
    output = tmp_path / "updated.3mf"

    # when
    write_3mf_preview(source, image, output_file_path=output)
    updated = inspect_3mf_structure(output)

    # then
    assert read_3mf_preview(updated, updated.previews[0]) == image.read_bytes()
    with pytest.raises(FileExistsError):
        write_3mf_preview(source, image, output_file_path=output)
    with pytest.raises(ValueError, match="3MF"):
        write_3mf_preview(source, image, output_file_path=tmp_path / "bad.zip")
    image.write_bytes(b"not a PNG")
    with pytest.raises(ValueError, match="PNG"):
        write_3mf_preview(source, image, output_file_path=tmp_path / "bad.3mf")


@pytest.mark.parametrize("invalid_path", ["_rels/.rels", "[Content_Types].xml"])
def test_write_preview_rejects_invalid_package_metadata(
    tmp_path: Path, invalid_path: str
) -> None:
    # given
    source = tmp_path / "source.3mf"
    original = FIXTURES / "prusa-fdm-roundtrip.3mf"
    with ZipFile(original) as archive, ZipFile(source, "w") as modified:
        for entry in archive.infolist():
            data = (
                b"<invalid/>"
                if entry.filename == invalid_path
                else archive.read(entry)
            )
            modified.writestr(entry, data)
    image = tmp_path / "preview.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\nimage")
    output = tmp_path / "updated.3mf"

    # when / then
    with pytest.raises(ValueError, match="Invalid 3MF package metadata"):
        write_3mf_preview(source, image, output_file_path=output)
    assert not output.exists()


@pytest.mark.parametrize("conflicting_default", [False, True])
def test_write_preview_handles_existing_paths_and_metadata_limits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conflicting_default: bool
) -> None:
    # given
    source = tmp_path / "source.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="pysl1c3r-thumbnail-1" Type="model" Target="/3D/3dmodel.model"/>'
            "</Relationships>",
        )
        archive.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            + (
                '<Default Extension="png" ContentType="application/octet-stream"/>'
                '<Override PartName="/Metadata/pysl1c3r-thumbnail-3.png" ContentType="image/png"/>'
                if conflicting_default
                else ""
            )
            + "</Types>",
        )
        archive.writestr("Metadata/pysl1c3r-thumbnail-2.png", b"old")
        archive.writestr("3D/3dmodel.model", MODEL)
    image = tmp_path / "image.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\nimage")
    output = tmp_path / "updated.3mf"

    # when
    write_3mf_preview(source, image, output_file_path=output)

    # then
    with ZipFile(output) as archive:
        assert archive.read("Metadata/pysl1c3r-thumbnail-2.png") == b"old"
        index = 4 if conflicting_default else 3
        assert (
            archive.read(f"Metadata/pysl1c3r-thumbnail-{index}.png")
            == image.read_bytes()
        )
        types = archive.read("[Content_Types].xml")
        assert b"image/png" in types
        if conflicting_default:
            assert b"/Metadata/pysl1c3r-thumbnail-4.png" in types
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.preview.RELATIONSHIP_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="metadata exceeds"):
        write_3mf_preview(
            source, image, output_file_path=tmp_path / "invalid.3mf"
        )
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.preview.PREVIEW_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="size limit"):
        write_3mf_preview(
            source, image, output_file_path=tmp_path / "oversized.3mf"
        )


@pytest.mark.parametrize(
    ("name", "scopes"),
    [
        ("prusa-fdm-roundtrip.3mf", [Project3MFPreviewScope.PROJECT]),
        (
            "bambu-auto-pa-line-dual.3mf",
            [Project3MFPreviewScope.PROJECT, Project3MFPreviewScope.PLATE],
        ),
    ],
)
def test_embedded_thumbnails_from_slicer_projects(name, scopes):
    project = inspect_3mf_structure(FIXTURES / name)
    assert [preview.scope for preview in project.previews] == scopes
    assert all(
        preview.format == Project3MFPreviewFormat.PNG
        for preview in project.previews
    )
    assert read_3mf_preview(project, project.previews[0]).startswith(
        b"\x89PNG\r\n\x1a\n"
    )
    if len(scopes) > 1:
        assert project.previews[1].plate_id == 1
        assert project.previews[0].path == project.previews[1].path


def test_relative_object_thumbnail(tmp_path):
    path = tmp_path / "object.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" thumbnail="../Metadata/my%20pic.jpg"/>'
            '</resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr("Metadata/my pic.jpg", b"\xff\xd8\xffrest")
    project = inspect_3mf_structure(path)
    preview = project.previews[0]
    assert preview.scope == Project3MFPreviewScope.OBJECT
    assert preview.object_id == 1
    assert preview.model_path == "3D/3dmodel.model"
    assert preview.format == Project3MFPreviewFormat.JPEG
    assert read_3mf_preview(project, preview) == b"\xff\xd8\xffrest"


@pytest.mark.parametrize(
    "path",
    [
        "../../outside.png",
        "/../outside.png",
        "%2e%2e/outside.png",
        "\\outside.png",
        "/",
        "https://example.com/a.png",
        "foo.png?x=1",
    ],
)
def test_unsafe_thumbnail_paths_are_rejected(path):
    with pytest.raises(ValueError):
        preview_path(path)


def test_preview_must_belong_to_project(tmp_path):
    path = tmp_path / "empty.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
    project = inspect_3mf_structure(path)
    preview = Project3MFPreview(
        path="other.png",
        format=Project3MFPreviewFormat.PNG,
        scope=Project3MFPreviewScope.PROJECT,
    )
    with pytest.raises(ValueError, match="does not belong"):
        read_3mf_preview(project, preview)


def test_external_relationship_is_rejected(tmp_path):
    path = tmp_path / "external.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Type="{RELATIONSHIP}" Target="https://example.com/image.png" TargetMode="External"/>'
            "</Relationships>",
        )
    with pytest.raises(ValueError, match="local archive"):
        inspect_3mf_structure(path)


def test_invalid_and_oversized_thumbnail(tmp_path, monkeypatch):
    path = tmp_path / "image.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/image.png", b"not a PNG")
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Type="{RELATIONSHIP}" Target="/Metadata/image.png"/>'
            "</Relationships>",
        )
    with pytest.raises(ValueError, match="Unsupported 3MF preview format"):
        inspect_3mf_structure(path)
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.preview.PREVIEW_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="preview exceeds size"):
        inspect_3mf_structure(path)


def test_relationship_size_limit(tmp_path, monkeypatch):
    path = tmp_path / "relations.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("_rels/.rels", "<Relationships/>")
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.preview.RELATIONSHIP_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="relationships exceed size"):
        inspect_3mf_structure(path)


def test_preview_archive_is_rechecked(tmp_path):
    path = tmp_path / "changed.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("image.png", b"\x89PNG\r\n\x1a\nrest")
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Type="{RELATIONSHIP}" Target="/image.png"/>'
            "</Relationships>",
        )
    project = inspect_3mf_structure(path)
    with ZipFile(path, "w") as archive:
        archive.writestr("image.png", b"\xff\xd8\xffrest")
    with pytest.raises(ValueError, match="format has changed"):
        read_3mf_preview(project, project.previews[0])
    with ZipFile(path, "a") as archive:
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr("image.png", b"\xff\xd8\xffrest")
    with pytest.raises(ValueError, match="duplicate paths"):
        read_3mf_preview(project, project.previews[0])


def test_missing_plate_and_object_thumbnails(tmp_path):
    path = tmp_path / "missing-previews.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" thumbnail="missing.png"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/>'
            '<metadata key="thumbnail_file" value="Metadata/missing.png"/>'
            "</plate></config>",
        )
    assert inspect_3mf_structure(path).previews == []

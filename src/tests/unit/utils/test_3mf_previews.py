from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPreview,
    Project3MFPreviewFormat,
    Project3MFPreviewScope,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_package import archive_path
from slicer_engine.utils.project_3mf_preview import read_3mf_preview

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"
MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)
RELATIONSHIP = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"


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


def test_missing_preview_references_are_not_reported_as_images(tmp_path):
    path = tmp_path / "missing-previews.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" thumbnail="missing-object.png"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Type="{RELATIONSHIP}" Target="/missing-project.png"/>'
            "</Relationships>",
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/>'
            '<metadata key="thumbnail_file" value="missing-plate.png"/>'
            "</plate></config>",
        )
    project = inspect_3mf_structure(path)
    assert project.previews == []
    assert project.plates is not None
    assert project.plates[0].thumbnail_path == "missing-plate.png"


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
        archive_path(path)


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
        "slicer_engine.utils.project_3mf_preview.PREVIEW_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="preview exceeds size"):
        inspect_3mf_structure(path)


def test_relationship_size_limit(tmp_path, monkeypatch):
    path = tmp_path / "relations.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("_rels/.rels", "<Relationships/>")
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf_package.RELATIONSHIP_SIZE_LIMIT", 1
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

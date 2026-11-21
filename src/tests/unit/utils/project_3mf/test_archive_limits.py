from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.preview import read_3mf_preview

__all__: list[str] = []

MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)


@pytest.mark.parametrize(
    ("limit", "value", "message"),
    [
        ("ARCHIVE_ENTRY_LIMIT", 1, "too many entries"),
        ("ARCHIVE_UNCOMPRESSED_SIZE_LIMIT", 100, "uncompressed size"),
    ],
)
def test_archive_limits_apply_before_decompression(
    tmp_path, monkeypatch, limit, value, message
):
    path = tmp_path / "large.3mf"
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("padding", b"a" * 10_000)
    monkeypatch.setattr(
        f"slicer_engine.utils.project_3mf.archive.{limit}", value
    )
    with pytest.raises(ValueError, match=message):
        inspect_3mf_structure(path)


def test_model_xml_size_is_limited(tmp_path, monkeypatch):
    path = tmp_path / "model.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf.xml.MODEL_XML_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="XML entry exceeds size limit"):
        inspect_3mf_structure(path)


def test_preview_revalidates_archive_limits(tmp_path, monkeypatch):
    path = tmp_path / "preview.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("image.png", b"\x89PNG\r\n\x1a\nrest")
        archive.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail" Target="/image.png"/>'
            "</Relationships>",
        )
    project = inspect_3mf_structure(path)
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf.archive.ARCHIVE_ENTRY_LIMIT", 1
    )
    with pytest.raises(ValueError, match="too many entries"):
        read_3mf_preview(project, project.previews[0])

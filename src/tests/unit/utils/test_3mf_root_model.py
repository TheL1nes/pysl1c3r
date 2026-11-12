from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

MODEL_RELATIONSHIP = (
    "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
)
RELATIONSHIPS_START = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
    '<resources><object id="1"/></resources><build><item objectid="1"/></build></model>'
)


def test_root_model_path_from_relationship(tmp_path: Path):
    project_path = tmp_path / "custom-root.3mf"
    with ZipFile(project_path, "w") as archive:
        archive.writestr(
            "3D/build file.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components><component objectid="2" '
            'p:path="/3D/my%20part.model"/></components></object></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "3D/my part.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="2"/></resources></model>',
        )
        archive.writestr(
            "_rels/.rels",
            RELATIONSHIPS_START
            + f'<Relationship Type="{MODEL_RELATIONSHIP}" Target="/3D/build%20file.model"/>'
            + "</Relationships>",
        )
        archive.writestr(
            "Metadata/Slic3r_PE_model.config",
            '<config><object id="1"><metadata key="name" value="part"/></object></config>',
        )
    result = inspect_3mf_structure(project_path)
    assert result.root_model_path == "3D/build file.model"
    assert result.objects[0].model_path == result.root_model_path
    assert result.objects[0].slicer_metadata[0].name == "part"
    assert result.instances[0].model_path == result.root_model_path
    assert result.objects[0].components[0].model_path == "3D/my part.model"
    assert (
        result.instances[0].placed_objects[0].model_path == "3D/my part.model"
    )


@pytest.mark.parametrize(
    ("relationship", "error"),
    [
        (
            f'<Relationship Type="{MODEL_RELATIONSHIP}" Target="/missing.model"/>',
            "Missing 3MF root model",
        ),
        (
            f'<Relationship Type="{MODEL_RELATIONSHIP}" Target="/3D/3dmodel.model"/><Relationship Type="{MODEL_RELATIONSHIP}" Target="/3D/3dmodel.model"/>',
            "multiple root model relationships",
        ),
        (
            f'<Relationship Type="{MODEL_RELATIONSHIP}" Target="https://example.com/model" TargetMode="External"/>',
            "local archive entry",
        ),
        (f'<Relationship Type="{MODEL_RELATIONSHIP}"/>', "no target"),
        (
            f'<Relationship Type="{MODEL_RELATIONSHIP}" Target="/../outside.model"/>',
            "Invalid 3MF archive reference",
        ),
    ],
)
def test_invalid_root_model_relationship(
    tmp_path: Path, relationship: str, error: str
):
    project_path = tmp_path / "invalid-root.3mf"
    with ZipFile(project_path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "_rels/.rels",
            RELATIONSHIPS_START + relationship + "</Relationships>",
        )
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project_path)


def test_missing_default_root_model(tmp_path: Path):
    project_path = tmp_path / "missing-root.3mf"
    with ZipFile(project_path, "w") as archive:
        archive.writestr("other.model", MODEL)
    with pytest.raises(ValueError, match="Missing 3MF root model"):
        inspect_3mf_structure(project_path)

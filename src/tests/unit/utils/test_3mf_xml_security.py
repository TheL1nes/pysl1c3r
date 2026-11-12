from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)


@pytest.mark.parametrize(
    ("entry", "root"),
    [
        ("3D/3dmodel.model", "model"),
        ("Metadata/model_settings.config", "config"),
        ("Metadata/Slic3r_PE_model.config", "config"),
        ("Metadata/slice_info.config", "config"),
        ("_rels/.rels", "Relationships"),
    ],
)
def test_dtd_is_rejected_before_entity_expansion(
    tmp_path: Path, entry: str, root: str
):
    path = tmp_path / "dtd.3mf"
    with ZipFile(path, "w") as archive:
        if entry != "3D/3dmodel.model":
            archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            entry,
            f'<!DOCTYPE {root} [<!ENTITY payload "expanded">]><{root}>&payload;</{root}>',
        )
    with pytest.raises(ValueError, match="DTD is not permitted"):
        inspect_3mf_structure(path)


def test_duplicate_object_identifiers_are_rejected(tmp_path: Path):
    path = tmp_path / "duplicate-objects.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="1"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
    with pytest.raises(ValueError, match="Duplicate 3MF object identifier"):
        inspect_3mf_structure(path)


def test_same_object_identifier_in_different_models_is_valid(tmp_path: Path):
    path = tmp_path / "separate-models.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components><component objectid="1" '
            'p:path="/3D/part.model"/></components></object></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources></model>',
        )
    project = inspect_3mf_structure(path)
    assert {(obj.model_path, obj.object_id) for obj in project.objects} == {
        ("3D/3dmodel.model", 1),
        ("3D/part.model", 1),
    }

from pathlib import Path
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFComponent,
    Project3MFObjectType,
    Project3MFPart,
    Project3MFPartReferenceStatus,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_parts import iter_3mf_bambu_part_references

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"


def test_bambu_part_ids_resolve_to_components():
    project = inspect_3mf_structure(FIXTURES / "bambu-auto-pa-line-dual.3mf")
    references = list(iter_3mf_bambu_part_references(project))
    assert len(references) == 16
    for reference in references:
        assert reference.status == Project3MFPartReferenceStatus.RESOLVED
        assert reference.component is not None
        assert reference.part.part_id == reference.component.object_id
        assert reference.component.model_path == "3D/Objects/object_1.model"
        assert reference.component_index == reference.part_index
    assert references[0].part.kind == "normal_part"
    assert references[1].part.kind == "modifier_part"
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    model_path = "3D/Objects/object_1.model"
    assert objects[(model_path, 1)].object_type == Project3MFObjectType.MODEL
    assert objects[(model_path, 2)].object_type == Project3MFObjectType.OTHER
    for instance in project.instances:
        parts = [
            reference
            for reference in references
            if reference.object_id == instance.object_id
            and reference.model_path == instance.model_path
        ]
        assert [
            placed.component_indices for placed in instance.placed_objects
        ] == [(part.component_index,) for part in parts]


def test_component_indices_distinguish_reused_nested_mesh(tmp_path: Path):
    path = tmp_path / "nested.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"><components>'
            '<component objectid="2" transform="1 0 0 0 1 0 0 0 1 1 0 0"/>'
            '<component objectid="2" transform="1 0 0 0 1 0 0 0 1 10 0 0"/>'
            '</components></object><object id="2"><components>'
            '<component objectid="3"/></components></object><object id="3"/>'
            '</resources><build><item objectid="1"/><item objectid="3"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    placements = project.instances[0].placed_objects
    assert [item.object_id for item in placements] == [3, 3]
    assert [item.component_indices for item in placements] == [(0, 0), (1, 0)]
    assert [item.transform.values[9] for item in placements] == [1, 10]
    assert project.instances[1].placed_objects[0].component_indices == ()


def test_3mf_object_types_and_default(tmp_path: Path):
    path = tmp_path / "types.3mf"
    types = ["model", "solidsupport", "support", "surface", "other"]
    objects = '<object id="1"/>' + "".join(
        f'<object id="{index}" type="{kind}"/>'
        for index, kind in enumerate(types, start=2)
    )
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f"<resources>{objects}</resources></model>",
        )
    project = inspect_3mf_structure(path)
    assert [obj.object_type for obj in project.objects] == [
        Project3MFObjectType.MODEL,
        *[Project3MFObjectType(kind) for kind in types],
    ]
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" type="unknown"/></resources></model>',
        )
    with pytest.raises(ValidationError):
        inspect_3mf_structure(path)


def test_missing_and_ambiguous_part_references():
    project = inspect_3mf_structure(FIXTURES / "bambu-auto-pa-line-dual.3mf")
    obj = project.objects[0]
    metadata = obj.slicer_metadata[0]
    metadata.parts = [
        Project3MFPart(),
        Project3MFPart(part_id=99),
        Project3MFPart(part_id=1),
    ]
    obj.components.append(
        Project3MFComponent(object_id=1, model_path="other.model")
    )
    references = list(iter_3mf_bambu_part_references(project))[:3]
    assert [reference.status for reference in references] == [
        Project3MFPartReferenceStatus.MISSING_ID,
        Project3MFPartReferenceStatus.MISSING_COMPONENT,
        Project3MFPartReferenceStatus.AMBIGUOUS,
    ]
    assert all(reference.component is None for reference in references)
    assert all(reference.component_index is None for reference in references)
    obj.components.pop()
    metadata.parts = [Project3MFPart(part_id=1), Project3MFPart(part_id=1)]
    references = list(iter_3mf_bambu_part_references(project))[:2]
    assert all(
        reference.status == Project3MFPartReferenceStatus.AMBIGUOUS
        for reference in references
    )
    assert all(reference.component is None for reference in references)
    metadata.source = Project3MFSource.PRUSA
    assert all(
        reference.object_id != obj.object_id
        for reference in iter_3mf_bambu_part_references(project)
    )

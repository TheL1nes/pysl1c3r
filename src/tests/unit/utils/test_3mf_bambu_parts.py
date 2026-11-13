from pathlib import Path
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFComponent,
    Project3MFObjectType,
    Project3MFPart,
    Project3MFPartReferenceStatus,
    Project3MFPartRole,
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
    assert references[0].part.role == Project3MFPartRole.MODEL
    assert references[1].part.role == Project3MFPartRole.MODIFIER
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


def test_part_matrices_from_bambu_and_prusa_projects():
    bambu = inspect_3mf_structure(FIXTURES / "bambu-auto-pa-line-dual.3mf")
    bambu_part = next(iter_3mf_bambu_part_references(bambu)).part
    assert bambu_part.volume_matrix is not None
    assert len(bambu_part.volume_matrix) == 16
    assert bambu_part.volume_matrix[0] == pytest.approx(298.02320036257123)
    assert bambu_part.volume_matrix[-1] == 1

    prusa = inspect_3mf_structure(FIXTURES / "prusa-fdm-roundtrip.3mf")
    parts = prusa.objects[0].slicer_metadata[0].parts
    assert parts[0].role == Project3MFPartRole.MODEL
    assert parts[1].role == Project3MFPartRole.NEGATIVE
    assert parts[0].volume_matrix == (
        1,
        0,
        0,
        0,
        0,
        1,
        0,
        0,
        0,
        0,
        1,
        0,
        0,
        0,
        0,
        1,
    )
    assert parts[1].volume_matrix is not None
    assert parts[1].volume_matrix[3] == pytest.approx(-75.454380247035118)
    assert parts[1].volume_matrix[7] == pytest.approx(-102.37710513478453)


def test_slicer_part_roles_keep_original_and_unknown_values(tmp_path: Path):
    path = tmp_path / "roles.3mf"
    bambu = [
        "normal_part",
        "negative_part",
        "modifier_part",
        "support_enforcer",
        "support_blocker",
        "future_type",
    ]
    prusa = [
        "ModelPart",
        "NegativeVolume",
        "ParameterModifier",
        "SupportEnforcer",
        "SupportBlocker",
        "future_type",
        "0",
        "1",
    ]
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1">'
            + "".join(
                f'<part id="{index}" subtype="{kind}"/>'
                for index, kind in enumerate(bambu, 1)
            )
            + '<part id="99"/></object></config>',
        )
        archive.writestr(
            "Metadata/Slic3r_PE_model.config",
            '<config><object id="1">'
            + "".join(
                f'<volume><metadata key="volume_type" value="{kind}"/></volume>'
                for kind in prusa
            )
            + '<volume><metadata key="modifier" value="1"/></volume>'
            '<volume><metadata key="volume_type" value="ModelPart"/>'
            '<metadata key="modifier" value="1"/></volume>'
            '<volume><metadata key="modifier" value="1"/>'
            '<metadata key="volume_type" value="ModelPart"/></volume>'
            '<volume><metadata key="modifier" value="0"/></volume>'
            + "</object></config>",
        )
    metadata = inspect_3mf_structure(path).objects[0].slicer_metadata
    expected = [
        Project3MFPartRole.MODEL,
        Project3MFPartRole.NEGATIVE,
        Project3MFPartRole.MODIFIER,
        Project3MFPartRole.SUPPORT_ENFORCER,
        Project3MFPartRole.SUPPORT_BLOCKER,
        None,
    ]
    assert [part.kind for part in metadata[0].parts] == [*bambu, None]
    assert [part.role for part in metadata[0].parts] == [*expected, None]
    assert [part.kind for part in metadata[1].parts] == [
        *prusa,
        None,
        "ModelPart",
        "ModelPart",
        None,
    ]
    assert [part.role for part in metadata[1].parts] == [
        *expected,
        Project3MFPartRole.MODEL,
        Project3MFPartRole.MODIFIER,
        Project3MFPartRole.MODIFIER,
        Project3MFPartRole.MODIFIER,
        Project3MFPartRole.MODEL,
        None,
    ]


@pytest.mark.parametrize("matrix", ["", "0 " * 15, "0 " * 17, "nan " * 16])
def test_invalid_part_matrix_is_rejected(tmp_path: Path, matrix: str):
    path = tmp_path / "invalid-matrix.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1"><part id="1">'
            f'<metadata key="matrix" value="{matrix}"/>'
            '</part><part id="2"/></object></config>',
        )
    with pytest.raises(ValidationError):
        inspect_3mf_structure(path)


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

from pathlib import Path

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFComponent,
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

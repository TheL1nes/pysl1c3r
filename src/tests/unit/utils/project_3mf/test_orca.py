from pathlib import Path

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"


def test_orca_project_with_missing_optional_preview():
    project = inspect_3mf_structure(FIXTURES / "orca-badge.3mf")

    assert project.orca_slicer_version == "2.5.0-dev"
    assert project.application == "BambuStudio-02.06.00.51"
    assert project.previews == []
    assert project.printers == []
    assert project.material_slots is None
    assert project.plates is not None
    assert len(project.plates[0].instances) == 3
    obj = next(item for item in project.objects if item.object_id == 18)
    metadata = obj.slicer_metadata[0]
    assert metadata.name == "OrcaSlicer Badge Horizontal"
    assert metadata.declared_extruder == 1
    assert {part.declared_extruder for part in metadata.parts} == {1, 2, 3, 4}

from pathlib import Path

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFComponent,
    Project3MFObject,
    Project3MFObjectMetadata,
    Project3MFPart,
    Project3MFSource,
    Project3MFUnit,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.normalization.parts import (
    direct_mesh_part_ranges,
    resolve_bambu_parts,
    unreferenced_objects,
)

__all__: list[str] = []


def test_real_bambu_project_keeps_part_assignments():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    obj = next(item for item in project.objects if item.object_id == 10)
    parts = resolve_bambu_parts(obj)
    assert len(parts) == 9
    assert [parts[index].declared_extruder for index in range(9)] == [
        1,
        2,
        2,
        2,
        2,
        3,
        1,
        4,
        4,
    ]


def test_unreferenced_objects_are_reported():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    unused = project.objects[0].model_copy(update={"object_id": 9999})
    project.objects.append(unused)
    assert unreferenced_objects(project) == [unused]


@pytest.mark.parametrize(
    "ranges,valid",
    [
        ([(0, 3), (4, 7)], True),
        ([(0, 3), (5, 7)], False),
        ([(0, 4), (4, 7)], False),
    ],
)
def test_direct_mesh_part_ranges(ranges: list[tuple[int, int]], valid: bool):
    obj = Project3MFObject(
        object_id=1,
        model_path="3D/3dmodel.model",
        unit=Project3MFUnit.MILLIMETER,
        slicer_metadata=[
            Project3MFObjectMetadata(
                source=Project3MFSource.BAMBU_COMPATIBLE,
                parts=[
                    Project3MFPart(first_triangle=first, last_triangle=last)
                    for first, last in ranges
                ],
            )
        ],
    )
    if valid:
        assert [bounds for _, bounds in direct_mesh_part_ranges(obj)] == ranges
    else:
        with pytest.raises(ValueError, match="triangle ranges"):
            direct_mesh_part_ranges(obj)


def test_missing_triangle_range_is_rejected():
    obj = Project3MFObject(
        object_id=1,
        model_path="3D/3dmodel.model",
        unit=Project3MFUnit.MILLIMETER,
        slicer_metadata=[
            Project3MFObjectMetadata(
                source=Project3MFSource.BAMBU_COMPATIBLE,
                parts=[Project3MFPart(first_triangle=0)],
            )
        ],
    )
    with pytest.raises(ValueError, match="Missing 3MF part triangle range"):
        direct_mesh_part_ranges(obj)


def test_missing_and_duplicate_part_metadata():
    obj = Project3MFObject(
        object_id=1,
        model_path="3D/3dmodel.model",
        unit=Project3MFUnit.MILLIMETER,
    )
    assert direct_mesh_part_ranges(obj) == []
    assert resolve_bambu_parts(obj) == {}
    metadata = Project3MFObjectMetadata(
        source=Project3MFSource.BAMBU_COMPATIBLE,
        parts=[Project3MFPart(first_triangle=0, last_triangle=0)],
    )
    obj.slicer_metadata = [metadata, metadata]
    with pytest.raises(ValueError, match="Multiple Bambu metadata"):
        direct_mesh_part_ranges(obj)
    with pytest.raises(ValueError, match="Multiple Bambu metadata"):
        resolve_bambu_parts(obj)


def test_component_without_part_metadata_is_rejected():
    obj = Project3MFObject(
        object_id=10,
        model_path="3D/3dmodel.model",
        unit=Project3MFUnit.MILLIMETER,
        components=[
            Project3MFComponent(object_id=item, model_path="3D/3dmodel.model")
            for item in (1, 2)
        ],
        slicer_metadata=[
            Project3MFObjectMetadata(
                source=Project3MFSource.BAMBU_COMPATIBLE,
                parts=[Project3MFPart(part_id=1)],
            )
        ],
    )
    with pytest.raises(ValueError, match="no part metadata"):
        resolve_bambu_parts(obj)


@pytest.mark.parametrize("component_ids", [(1, 1), (2,)])
def test_ambiguous_or_missing_part_is_rejected(component_ids: tuple[int, ...]):
    obj = Project3MFObject(
        object_id=10,
        model_path="3D/3dmodel.model",
        unit=Project3MFUnit.MILLIMETER,
        components=[
            Project3MFComponent(object_id=item, model_path="3D/3dmodel.model")
            for item in component_ids
        ],
        slicer_metadata=[
            Project3MFObjectMetadata(
                source=Project3MFSource.BAMBU_COMPATIBLE,
                parts=[Project3MFPart(part_id=1)],
            )
        ],
    )
    with pytest.raises(ValueError, match="missing or ambiguous"):
        resolve_bambu_parts(obj)

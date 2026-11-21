from pathlib import Path
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPlateReferenceStatus,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"


def test_multiple_plates_resolve_object_instances_to_build_items(
    tmp_path: Path,
):
    path = tmp_path / "plates.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}"><resources><object id="1"/><object id="2"/></resources>'
            '<build><item objectid="1"/><item objectid="1" transform="1 0 0 0 1 0 0 0 1 30 0 0"/>'
            '<item objectid="2"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/>'
            '<model_instance><metadata key="object_id" value="1"/><metadata key="instance_id" value="1"/></model_instance>'
            '<model_instance><metadata key="object_id" value="2"/><metadata key="instance_id" value="0"/></model_instance>'
            '</plate><plate><metadata key="plater_id" value="2"/>'
            '<model_instance><metadata key="object_id" value="1"/><metadata key="instance_id" value="0"/></model_instance>'
            "</plate></config>",
        )
    project = inspect_3mf_structure(path)
    assert project.plates is not None
    first, second = project.plates
    assert [item.build_item_index for item in first.instances] == [1, 2]
    assert [item.build_item_index for item in second.instances] == [0]
    assert all(
        item.status == Project3MFPlateReferenceStatus.RESOLVED
        for plate in project.plates
        for item in plate.instances
    )
    build_index = first.instances[0].build_item_index
    assert build_index is not None
    assert project.instances[build_index].transform.values[9] == 30


def test_ambiguous_or_missing_references_are_not_guessed(tmp_path: Path):
    path = tmp_path / "ambiguous.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}" xmlns:p="{PRODUCTION}"><resources>'
            '<object id="1"/><object id="2"/></resources><build>'
            '<item objectid="1"/><item objectid="2"/>'
            '<item objectid="1" p:path="/3D/part.model"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            f'<model xmlns="{CORE}"><resources><object id="1"/></resources></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/>'
            '<model_instance><metadata key="object_id" value="1"/><metadata key="instance_id" value="0"/></model_instance>'
            '<model_instance><metadata key="object_id" value="2"/><metadata key="instance_id" value="3"/></model_instance>'
            '<model_instance><metadata key="object_id" value="42"/><metadata key="instance_id" value="0"/></model_instance>'
            "</plate></config>",
        )
    project = inspect_3mf_structure(path)
    assert project.plates is not None
    references = project.plates[0].instances
    assert [item.status for item in references] == [
        Project3MFPlateReferenceStatus.AMBIGUOUS,
        Project3MFPlateReferenceStatus.MISSING,
        Project3MFPlateReferenceStatus.MISSING,
    ]
    assert all(item.build_item_index is None for item in references)

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import Project3MFPart
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.normalization import part as conversion
from slicer_engine.utils.project_3mf.normalization.part import (
    write_normalized_part,
)

__all__: list[str] = []


def test_normalized_part_preserves_real_bambu_assignment():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    objects = {
        (item.model_path, item.object_id): item for item in project.objects
    }
    instance = project.instances[0]
    root = objects[(instance.model_path, instance.object_id)]
    vertices, triangles = BytesIO(), BytesIO()
    with ZipFile(source) as archive:
        part = write_normalized_part(
            archive,
            objects,
            root,
            instance.placed_objects[0],
            project.unit,
            vertices,
            triangles,
            0,
        )
    assert part.vertices > 0
    assert part.triangles > 0
    assert part.metadata is not None
    assert part.metadata.declared_extruder == 1
    assert vertices.getvalue().startswith(b"<vertex ")
    assert triangles.getvalue().startswith(b"<triangle ")


@pytest.mark.parametrize("problem", ["nested", "placement", "missing", "size"])
def test_invalid_part_mappings_are_rejected(
    problem: str, monkeypatch: pytest.MonkeyPatch
):
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    objects = {
        (item.model_path, item.object_id): item for item in project.objects
    }
    instance = project.instances[0]
    root = objects[(instance.model_path, instance.object_id)]
    placement = instance.placed_objects[0]
    direct_part = None
    if problem == "nested":
        direct_part = Project3MFPart()
    elif problem == "placement":
        placement = placement.model_copy(update={"object_id": 9999})
    elif problem == "missing":
        root.slicer_metadata = []
    else:
        monkeypatch.setattr(conversion, "MODEL_XML_SIZE_LIMIT", 1)
    with ZipFile(source) as archive, pytest.raises(ValueError):
        write_normalized_part(
            archive,
            objects,
            root,
            placement,
            project.unit,
            BytesIO(),
            BytesIO(),
            0,
            direct_part=direct_part,
        )

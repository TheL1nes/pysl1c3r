from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFUnit,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

__all__: list[str] = []


FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"


def test_component_transform_is_composed_in_build_order(tmp_path):
    project = tmp_path / "transforms.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="1" transform="1 0 0 0 1 0 0 0 1 2 0 0"/>'
            "</components></object></resources><build>"
            '<item objectid="2" transform="0 1 0 -1 0 0 0 0 1 10 20 0"/>'
            "</build></model>",
        )
    result = inspect_3mf_structure(project)
    placed = result.instances[0].placed_objects[0]
    assert placed.object_id == 1
    assert placed.component_indices == (0,)
    assert placed.transform.values == pytest.approx(
        (0, 1, 0, -1, 0, 0, 0, 0, 1, 10, 22, 0)
    )


def test_repeated_component_references_keep_distinct_paths(tmp_path):
    project = tmp_path / "components.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="1"/><component objectid="1"/>'
            '</components></object><object id="3"><components>'
            '<component objectid="2"/></components></object></resources>'
            '<build><item objectid="3"/></build></model>',
        )
    placed = inspect_3mf_structure(project).instances[0].placed_objects
    assert [item.component_indices for item in placed] == [(0, 0), (0, 1)]


def test_component_cycles_are_rejected(tmp_path):
    project = tmp_path / "cycle.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"><components><component objectid="1"/>'
            '</components></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
    with pytest.raises(ValueError, match="Cyclic 3MF components"):
        inspect_3mf_structure(project)


def test_mixed_model_units_are_converted_to_root_unit(tmp_path):
    project = tmp_path / "mixed-units.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components>'
            '<component objectid="2" p:path="/3D/part.model"/>'
            '</components></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
        archive.writestr(
            "3D/part.model",
            '<model unit="inch" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="2"/></resources></model>',
        )
    placed = inspect_3mf_structure(project).instances[0].placed_objects[0]
    assert placed.unit == Project3MFUnit.INCH
    assert placed.transform.values == pytest.approx(
        (25.4, 0, 0, 0, 25.4, 0, 0, 0, 25.4, 0, 0, 0)
    )


def test_non_finite_transforms_are_rejected(tmp_path):
    project = tmp_path / "non-finite.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources>'
            '<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 nan 0 0"/>'
            "</build></model>",
        )
    with pytest.raises(ValueError, match="finite number"):
        inspect_3mf_structure(project)


def test_component_placement_limit(tmp_path, monkeypatch):
    project = tmp_path / "many-components.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="1"/></components></object></resources>'
            '<build><item objectid="2"/></build></model>',
        )
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf.placement.MODEL_PLACEMENT_LIMIT", 1
    )
    with pytest.raises(ValueError, match="component placement limit"):
        inspect_3mf_structure(project)

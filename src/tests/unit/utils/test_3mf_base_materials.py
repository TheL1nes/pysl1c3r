import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"


def test_base_materials_are_separate_from_filament_slots(tmp_path: Path):
    project_path = tmp_path / "materials.3mf"
    with ZipFile(project_path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}" xmlns:p="{PRODUCTION}">'
            '<resources><basematerials id="5">'
            '<base name="Design A" displaycolor="#112233"/>'
            '<base name="Design B" displaycolor="#44556677"/>'
            '</basematerials><object id="1" pid="5" pindex="1"/>'
            '<object id="2"><components><component objectid="3" '
            'p:path="/3D/part.model"/></components></object></resources>'
            '<build><item objectid="1"/><item objectid="2"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            f'<model xmlns="{CORE}"><resources><basematerials id="5">'
            '<base name="External" displaycolor="#abcdef"/></basematerials>'
            '<object id="3" pid="5" pindex="0"/></resources></model>',
        )
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                {"filament_colour": ["#FF0000"], "filament_type": ["PLA"]}
            ),
        )
    project = inspect_3mf_structure(project_path)
    groups = {group.model_path: group for group in project.base_material_groups}
    assert [
        material.display_color
        for material in groups["3D/3dmodel.model"].materials
    ] == [
        "#112233",
        "#44556677",
    ]
    assert groups["3D/part.model"].materials[0].name == "External"
    assert (
        project.objects[0].property_group_id,
        project.objects[0].property_index,
    ) == (5, 1)
    assert project.material_slots is not None
    assert project.material_slots[0].color == "#FF0000"
    assert project.material_slots[0].material == "PLA"


@pytest.mark.parametrize(
    ("resources", "error"),
    [
        (
            '<basematerials id="1"><base name="x" displaycolor="red"/></basematerials>',
            "String should match pattern",
        ),
        (
            '<basematerials id="1"><base name="x" displaycolor="#FFFFFF"/></basematerials><object id="1"/>',
            "Duplicate 3MF resource identifier",
        ),
    ],
)
def test_invalid_base_materials(tmp_path: Path, resources: str, error: str):
    project_path = tmp_path / "invalid.3mf"
    with ZipFile(project_path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}"><resources>{resources}</resources></model>',
        )
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project_path)

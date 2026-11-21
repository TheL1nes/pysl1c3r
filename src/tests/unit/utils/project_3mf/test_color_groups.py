import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MATERIAL = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"


def test_color_group_is_distinct_from_base_and_filament_colors(tmp_path: Path):
    path = tmp_path / "color-groups.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}" xmlns:m="{MATERIAL}"><resources>'
            '<basematerials id="2"><base name="base" displaycolor="#112233"/></basematerials>'
            '<m:colorgroup id="3" displaypropertiesid="4">'
            '<m:color color="#445566"/><m:color color="#778899AA"/>'
            '</m:colorgroup><object id="1" pid="3" pindex="1"/>'
            '</resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps({"filament_colour": ["#FF0000"]}),
        )
    project = inspect_3mf_structure(path)
    group = project.color_groups[0]
    assert (group.model_path, group.group_id, group.display_properties_id) == (
        "3D/3dmodel.model",
        3,
        4,
    )
    assert group.colors == ["#445566", "#778899AA"]
    assert (
        project.objects[0].property_group_id,
        project.objects[0].property_index,
    ) == (3, 1)
    assert (
        project.base_material_groups[0].materials[0].display_color == "#112233"
    )
    assert project.material_slots is not None
    assert project.material_slots[0].color == "#FF0000"


@pytest.mark.parametrize(
    ("resources", "error"),
    [
        (
            '<m:colorgroup id="2"><m:color color="invalid"/></m:colorgroup>',
            "String should match pattern",
        ),
        (
            '<m:colorgroup id="1"><m:color color="#FFFFFF"/></m:colorgroup><object id="1"/>',
            "Duplicate 3MF resource identifier",
        ),
        (
            '<m:colorgroup id="2"><m:color/></m:colorgroup>',
            "Input should be a valid string",
        ),
    ],
)
def test_invalid_color_groups_are_rejected(
    tmp_path: Path, resources: str, error: str
):
    path = tmp_path / "invalid.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{CORE}" xmlns:m="{MATERIAL}"><resources>{resources}</resources></model>',
        )
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(path)

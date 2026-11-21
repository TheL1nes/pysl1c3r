from xml.etree import ElementTree

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFBaseMaterial,
    Project3MFBaseMaterialGroup,
    Project3MFColorGroup,
)

__all__ = ["read_base_materials", "read_color_groups"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MATERIAL_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
)


def read_base_materials(
    model: ElementTree.Element, model_path: str
) -> list[Project3MFBaseMaterialGroup]:
    namespace = {"core": CORE_NAMESPACE}
    groups = []
    for group in model.findall("core:resources/core:basematerials", namespace):
        materials = [
            Project3MFBaseMaterial.model_validate(
                {
                    "name": item.get("name"),
                    "display_color": item.get("displaycolor"),
                }
            )
            for item in group.findall("core:base", namespace)
        ]
        groups.append(
            Project3MFBaseMaterialGroup.model_validate(
                {
                    "group_id": group.get("id"),
                    "model_path": model_path,
                    "materials": materials,
                }
            )
        )
    return groups


def read_color_groups(
    model: ElementTree.Element, model_path: str
) -> list[Project3MFColorGroup]:
    namespace = {"core": CORE_NAMESPACE, "material": MATERIAL_NAMESPACE}
    return [
        Project3MFColorGroup.model_validate(
            {
                "group_id": group.get("id"),
                "model_path": model_path,
                "display_properties_id": group.get("displaypropertiesid"),
                "colors": [
                    item.get("color")
                    for item in group.findall("material:color", namespace)
                ],
            }
        )
        for group in model.findall(
            "core:resources/material:colorgroup", namespace
        )
    ]

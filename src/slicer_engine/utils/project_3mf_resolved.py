from collections.abc import Iterator

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFBaseMaterialGroup,
    Project3MFColorGroup,
    Project3MFObject,
    Project3MFPropertyKind,
    Project3MFPropertyStatus,
    Project3MFResolvedTriangleProperty,
    Project3MFTriangleProperty,
)
from slicer_engine.utils.project_3mf_triangles import (
    iter_3mf_triangle_properties,
)

__all__ = ["iter_3mf_resolved_triangle_properties"]


def resolve_triangle_property(
    triangle: Project3MFTriangleProperty,
    obj: Project3MFObject,
    base_groups: dict[int, Project3MFBaseMaterialGroup],
    color_groups: dict[int, Project3MFColorGroup],
) -> Project3MFResolvedTriangleProperty:
    group_id = (
        triangle.property_group_id
        if triangle.property_group_id is not None
        else obj.property_group_id
    )
    first = (
        triangle.first_property_index
        if triangle.first_property_index is not None
        else obj.property_index
    )
    if (
        triangle.second_property_index is None
        or triangle.third_property_index is None
    ):
        second, third = first, first
    else:
        second, third = (
            triangle.second_property_index,
            triangle.third_property_index,
        )
    result = Project3MFResolvedTriangleProperty(
        model_path=triangle.model_path,
        object_id=triangle.object_id,
        triangle_index=triangle.triangle_index,
        property_group_id=group_id,
        property_indices=(first, second, third),
        status=Project3MFPropertyStatus.NO_PROPERTY,
    )
    if group_id is None:
        if first is not None or second is not None or third is not None:
            result.status = Project3MFPropertyStatus.MISSING_GROUP
        return result
    if first is None or second is None or third is None:
        result.status = Project3MFPropertyStatus.MISSING_INDEX
        return result
    indices = (first, second, third)
    if group_id in base_groups:
        group = base_groups[group_id]
        result.kind = Project3MFPropertyKind.BASE_MATERIAL
        if any(index >= len(group.materials) for index in indices):
            result.status = Project3MFPropertyStatus.INVALID_INDEX
        elif len(set(indices)) != 1:
            result.status = Project3MFPropertyStatus.INVALID_BASE_GRADIENT
        else:
            material = group.materials[first]
            result.material_names = (
                material.name,
                material.name,
                material.name,
            )
            result.display_colors = (
                material.display_color,
                material.display_color,
                material.display_color,
            )
            result.status = Project3MFPropertyStatus.RESOLVED
    elif group_id in color_groups:
        group = color_groups[group_id]
        result.kind = Project3MFPropertyKind.COLOR
        if any(index >= len(group.colors) for index in indices):
            result.status = Project3MFPropertyStatus.INVALID_INDEX
        else:
            result.model_colors = (
                group.colors[first],
                group.colors[second],
                group.colors[third],
            )
            result.status = Project3MFPropertyStatus.RESOLVED
    else:
        result.status = Project3MFPropertyStatus.UNKNOWN_GROUP
    return result


def iter_3mf_resolved_triangle_properties(
    project: Project3MF, model_path: str
) -> Iterator[Project3MFResolvedTriangleProperty]:
    objects = {
        item.object_id: item
        for item in project.objects
        if item.model_path == model_path
    }
    base_groups = {
        item.group_id: item
        for item in project.base_material_groups
        if item.model_path == model_path
    }
    color_groups = {
        item.group_id: item
        for item in project.color_groups
        if item.model_path == model_path
    }
    for triangle in iter_3mf_triangle_properties(
        project, model_path, include_unassigned=True
    ):
        yield resolve_triangle_property(
            triangle, objects[triangle.object_id], base_groups, color_groups
        )

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFObject,
    Project3MFPart,
    Project3MFSource,
)

__all__ = [
    "direct_mesh_part_ranges",
    "resolve_bambu_parts",
    "unreferenced_objects",
]


def direct_mesh_part_ranges(
    obj: Project3MFObject,
) -> list[tuple[Project3MFPart, tuple[int, int]]]:
    if obj.components:
        return []
    metadata = [
        item
        for item in obj.slicer_metadata
        if item.source == Project3MFSource.BAMBU_COMPATIBLE and item.parts
    ]
    if len(metadata) > 1:
        raise ValueError("Multiple Bambu metadata entries for one object")
    if not metadata:
        return []
    result = []
    for part in metadata[0].parts:
        if part.first_triangle is None or part.last_triangle is None:
            raise ValueError("Missing 3MF part triangle range")
        result.append((part, (part.first_triangle, part.last_triangle)))
    end = 0
    for first, last in sorted(bounds for _, bounds in result):
        if first != end or last < first:
            raise ValueError(
                "Overlapping or incomplete 3MF part triangle ranges"
            )
        end = last + 1
    return result


def unreferenced_objects(project: Project3MF) -> list[Project3MFObject]:
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    pending = [(item.model_path, item.object_id) for item in project.instances]
    visited: set[tuple[str, int]] = set()
    while pending:
        key = pending.pop()
        if key in visited:
            continue
        visited.add(key)
        pending.extend(
            (component.model_path, component.object_id)
            for component in objects[key].components
        )
    return [
        obj
        for obj in project.objects
        if (obj.model_path, obj.object_id) not in visited
    ]


def resolve_bambu_parts(obj: Project3MFObject) -> dict[int, Project3MFPart]:
    metadata = [
        item
        for item in obj.slicer_metadata
        if item.source == Project3MFSource.BAMBU_COMPATIBLE
    ]
    if len(metadata) > 1:
        raise ValueError("Multiple Bambu metadata entries for one object")
    if not metadata:
        return {}
    parts = metadata[0].parts
    result: dict[int, Project3MFPart] = {}
    for part in parts:
        matches = [
            index
            for index, component in enumerate(obj.components)
            if component.object_id == part.part_id
        ]
        if part.part_id is None or len(matches) != 1 or matches[0] in result:
            raise ValueError("Bambu part reference is missing or ambiguous")
        result[matches[0]] = part
    if obj.components and len(result) != len(obj.components):
        raise ValueError("Bambu component has no part metadata")
    return result

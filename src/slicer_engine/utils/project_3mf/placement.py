from slicer_engine.schemas.engines.project_3mf import (
    Project3MFInstance,
    Project3MFObject,
    Project3MFPlacedObject,
    Project3MFTransform,
    Project3MFUnit,
)

__all__ = ["resolve_placements", "validate_model_references"]

MODEL_PLACEMENT_LIMIT = 100_000
UNIT_IN_MM = {
    Project3MFUnit.MICRON: 0.001,
    Project3MFUnit.MILLIMETER: 1.0,
    Project3MFUnit.CENTIMETER: 10.0,
    Project3MFUnit.INCH: 25.4,
    Project3MFUnit.FOOT: 304.8,
    Project3MFUnit.METER: 1000.0,
}


def compose_transforms(
    child: Project3MFTransform, parent: Project3MFTransform
) -> Project3MFTransform:
    first, second = child.values, parent.values
    values = [
        sum(
            first[row * 3 + axis] * second[axis * 3 + column]
            for axis in range(3)
        )
        + (second[9 + column] if row == 3 else 0)
        for row in range(4)
        for column in range(3)
    ]
    return Project3MFTransform.model_validate({"values": values})


def transform_between_units(
    transform: Project3MFTransform,
    source: Project3MFUnit,
    target: Project3MFUnit,
) -> Project3MFTransform:
    ratio = UNIT_IN_MM[source] / UNIT_IN_MM[target]
    values = [
        value * ratio if index < 9 else value
        for index, value in enumerate(transform.values)
    ]
    return Project3MFTransform.model_validate({"values": values})


def resolve_placements(
    objects: list[Project3MFObject],
    instances: list[Project3MFInstance],
    root_unit: Project3MFUnit,
) -> None:
    index = {(item.model_path, item.object_id): item for item in objects}
    placement_count = 0
    for instance in instances:
        pending: list[
            tuple[
                str,
                int,
                Project3MFTransform,
                frozenset[tuple[str, int]],
                tuple[int, ...],
            ]
        ] = [
            (
                instance.model_path,
                instance.object_id,
                transform_between_units(
                    instance.transform,
                    index[(instance.model_path, instance.object_id)].unit,
                    root_unit,
                ),
                frozenset(),
                (),
            )
        ]
        while pending:
            placement_count += 1
            if placement_count > MODEL_PLACEMENT_LIMIT:
                raise ValueError("3MF component placement limit exceeded")
            path, object_id, transform, ancestors, component_indices = (
                pending.pop()
            )
            key = (path, object_id)
            if key in ancestors:
                raise ValueError(f"Cyclic 3MF components: {object_id}")
            obj = index[key]
            if not obj.components:
                instance.placed_objects.append(
                    Project3MFPlacedObject(
                        object_id=object_id,
                        model_path=path,
                        unit=obj.unit,
                        transform=transform,
                        component_indices=component_indices,
                    )
                )
                continue
            for component_index in reversed(range(len(obj.components))):
                component = obj.components[component_index]
                target = index[(component.model_path, component.object_id)]
                next_transform = compose_transforms(
                    transform_between_units(
                        component.transform, target.unit, obj.unit
                    ),
                    transform,
                )
                pending.append(
                    (
                        component.model_path,
                        component.object_id,
                        next_transform,
                        ancestors | {key},
                        (*component_indices, component_index),
                    )
                )


def validate_model_references(
    objects: list[Project3MFObject], instances: list[Project3MFInstance]
) -> None:
    object_ids = {(item.model_path, item.object_id) for item in objects}
    for instance in instances:
        if (instance.model_path, instance.object_id) not in object_ids:
            raise ValueError(f"Missing 3MF build object: {instance.object_id}")
    for item in objects:
        for component in item.components:
            if (component.model_path, component.object_id) not in object_ids:
                raise ValueError(
                    f"Missing 3MF component object: {component.object_id}"
                )

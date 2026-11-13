from pathlib import Path, PurePosixPath
from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFComponent,
    Project3MFInstance,
    Project3MFObject,
    Project3MFObjectMetadata,
    Project3MFPart,
    Project3MFPlacedObject,
    Project3MFPlate,
    Project3MFPlateInstance,
    Project3MFPlateReferenceStatus,
    Project3MFSource,
    Project3MFTransform,
    Project3MFUnit,
)

__all__ = ["inspect_3mf_structure"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
)
MODEL_PATH = "3D/3dmodel.model"
BAMBU_SETTINGS_PATH = "Metadata/model_settings.config"
PRUSA_SETTINGS_PATH = "Metadata/Slic3r_PE_model.config"
XML_SIZE_LIMIT = 64 * 1024 * 1024
MODEL_STRUCTURE_ELEMENT_LIMIT = 100_000
MODEL_STRUCTURE_TEXT_LIMIT = 16 * 1024 * 1024
MODEL_PLACEMENT_LIMIT = 100_000
UNIT_IN_MM = {
    Project3MFUnit.MICRON: 0.001,
    Project3MFUnit.MILLIMETER: 1.0,
    Project3MFUnit.CENTIMETER: 10.0,
    Project3MFUnit.INCH: 25.4,
    Project3MFUnit.FOOT: 304.8,
    Project3MFUnit.METER: 1000.0,
}


class ModelStructureBuilder:
    def __init__(self) -> None:
        self.builder = ElementTree.TreeBuilder()
        self.skipped_depth = 0
        self.element_count = 0
        self.text_length = 0

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        if self.skipped_depth or tag in (
            f"{{{CORE_NAMESPACE}}}vertex",
            f"{{{CORE_NAMESPACE}}}triangle",
        ):
            self.skipped_depth += 1
            return
        self.element_count += 1
        if self.element_count > MODEL_STRUCTURE_ELEMENT_LIMIT:
            raise ValueError("3MF model structure contains too many elements")
        self.builder.start(tag, attrs)

    def end(self, tag: str) -> None:
        if self.skipped_depth:
            self.skipped_depth -= 1
            return
        self.builder.end(tag)

    def data(self, data: str) -> None:
        if not self.skipped_depth:
            self.text_length += len(data)
            if self.text_length > MODEL_STRUCTURE_TEXT_LIMIT:
                raise ValueError("3MF model structure contains too much text")
            self.builder.data(data)

    def close(self) -> ElementTree.Element:
        return self.builder.close()


def read_xml(
    archive: ZipFile, path: str, *, model: bool = False
) -> ElementTree.Element:
    info = archive.getinfo(path)
    if not model and info.file_size > XML_SIZE_LIMIT:
        raise ValueError(f"3MF XML entry exceeds size limit: {path}")
    with archive.open(info) as stream:
        if model:
            parser = ElementTree.XMLParser(target=ModelStructureBuilder())
            return ElementTree.parse(stream, parser=parser).getroot()
        return ElementTree.parse(stream).getroot()


def transform_from_xml(value: str | None) -> Project3MFTransform:
    if value is None:
        return Project3MFTransform()
    values = value.split()
    if len(values) != 12:
        raise ValueError("3MF transform must contain 12 values")
    return Project3MFTransform.model_validate({"values": values})


def read_plates(
    archive: ZipFile, build_items: list[Project3MFInstance]
) -> list[Project3MFPlate] | None:
    if BAMBU_SETTINGS_PATH not in archive.namelist():
        return None
    root = read_xml(archive, BAMBU_SETTINGS_PATH)
    indexed_items: dict[int, dict[str, list[int]]] = {}
    for index, item in enumerate(build_items):
        indexed_items.setdefault(item.object_id, {}).setdefault(
            item.model_path, []
        ).append(index)
    plates = []
    for plate in root.findall("plate"):
        metadata = {
            item.get("key"): item.get("value")
            for item in plate.findall("metadata")
        }
        instances = []
        for instance in plate.findall("model_instance"):
            values = {
                item.get("key"): item.get("value")
                for item in instance.findall("metadata")
            }
            reference = Project3MFPlateInstance.model_validate(
                {
                    "object_id": values.get("object_id"),
                    "instance_id": values.get("instance_id"),
                    "status": Project3MFPlateReferenceStatus.MISSING,
                }
            )
            matching_paths = indexed_items.get(reference.object_id, {})
            if len(matching_paths) > 1:
                reference.status = Project3MFPlateReferenceStatus.AMBIGUOUS
            elif matching_paths:
                matching_indices = next(iter(matching_paths.values()))
                if reference.instance_id < len(matching_indices):
                    reference.status = Project3MFPlateReferenceStatus.RESOLVED
                    reference.build_item_index = matching_indices[
                        reference.instance_id
                    ]
            instances.append(reference)
        plates.append(
            Project3MFPlate.model_validate(
                {
                    "plate_id": metadata.get("plater_id"),
                    "name": metadata.get("plater_name") or None,
                    "instances": instances,
                }
            )
        )
    return plates


def read_object_metadata(
    archive: ZipFile, objects: list[Project3MFObject]
) -> None:
    names = archive.namelist()
    model_objects = {
        item.object_id: item
        for item in objects
        if item.model_path == MODEL_PATH
    }
    for path, source in (
        (BAMBU_SETTINGS_PATH, Project3MFSource.BAMBU),
        (PRUSA_SETTINGS_PATH, Project3MFSource.PRUSA),
    ):
        if path not in names:
            continue
        root = read_xml(archive, path)
        seen: set[int] = set()
        for item in root.findall("object"):
            object_id = int(item.get("id", ""))
            if object_id in seen:
                raise ValueError(f"Duplicate 3MF object metadata: {object_id}")
            seen.add(object_id)
            if object_id not in model_objects:
                raise ValueError(f"Missing 3MF metadata object: {object_id}")
            metadata = {
                entry.get("key"): entry.get("value")
                for entry in item.findall("metadata")
            }
            parts = []
            for part in list(item.findall("part")) + list(
                item.findall("volume")
            ):
                values = {
                    entry.get("key"): entry.get("value")
                    for entry in part.findall("metadata")
                }
                parts.append(
                    Project3MFPart.model_validate(
                        {
                            "part_id": part.get("id"),
                            "name": values.get("name"),
                            "kind": part.get("subtype")
                            or values.get("volume_type"),
                            "first_triangle": part.get("firstid"),
                            "last_triangle": part.get("lastid"),
                        }
                    )
                )
            model_objects[object_id].slicer_metadata.append(
                Project3MFObjectMetadata(
                    source=source, name=metadata.get("name"), parts=parts
                )
            )


def read_models(
    archive: ZipFile, root: ElementTree.Element
) -> tuple[list[Project3MFObject], list[Project3MFInstance]]:
    names = set(archive.namelist())
    namespace = {"core": CORE_NAMESPACE}
    objects: list[Project3MFObject] = []
    instances: list[Project3MFInstance] = []
    pending = [MODEL_PATH]
    visited: set[str] = set()
    for item in root.findall("core:build/core:item", namespace):
        target = item.get(f"{{{PRODUCTION_NAMESPACE}}}path")
        target = target.lstrip("/") if target else MODEL_PATH
        if target not in names:
            raise ValueError(f"Missing 3MF build model: {target}")
        pending.append(target)
        instances.append(
            Project3MFInstance.model_validate(
                {
                    "object_id": item.get("objectid"),
                    "model_path": target,
                    "transform": transform_from_xml(item.get("transform")),
                    "printable": item.get("printable", "1"),
                }
            )
        )
    while pending:
        model_path = pending.pop()
        if model_path in visited:
            continue
        visited.add(model_path)
        model = (
            root
            if model_path == MODEL_PATH
            else read_xml(archive, model_path, model=True)
        )
        if model.tag != f"{{{CORE_NAMESPACE}}}model":
            raise ValueError("Invalid 3MF model namespace")
        for item in model.findall("core:resources/core:object", namespace):
            components = []
            for component in item.findall(
                "core:components/core:component", namespace
            ):
                target = component.get(f"{{{PRODUCTION_NAMESPACE}}}path")
                target = target.lstrip("/") if target else model_path
                if target not in names:
                    raise ValueError(f"Missing 3MF component model: {target}")
                pending.append(target)
                components.append(
                    Project3MFComponent.model_validate(
                        {
                            "object_id": component.get("objectid"),
                            "model_path": target,
                            "transform": transform_from_xml(
                                component.get("transform")
                            ),
                        }
                    )
                )
            objects.append(
                Project3MFObject.model_validate(
                    {
                        "object_id": item.get("id"),
                        "name": item.get("name"),
                        "model_path": model_path,
                        "unit": model.get("unit", "millimeter"),
                        "components": components,
                    }
                )
            )
    validate_model_references(objects, instances)
    return objects, instances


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
            tuple[str, int, Project3MFTransform, frozenset[tuple[str, int]]]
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
            )
        ]
        while pending:
            placement_count += 1
            if placement_count > MODEL_PLACEMENT_LIMIT:
                raise ValueError("3MF component placement limit exceeded")
            path, object_id, transform, ancestors = pending.pop()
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
                    )
                )
                continue
            for component in reversed(obj.components):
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
                    )
                )


def inspect_3mf_structure(path: Path) -> Project3MF:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("3MF archive contains duplicate paths")
        for name in names:
            parts = PurePosixPath(name)
            if parts.is_absolute() or ".." in parts.parts or "\\" in name:
                raise ValueError(f"Unsafe 3MF archive path: {name}")
        root = read_xml(archive, MODEL_PATH, model=True)
        namespace = {"core": CORE_NAMESPACE}
        objects, instances = read_models(archive, root)
        read_object_metadata(archive, objects)
        resolve_placements(
            objects, instances, Project3MFUnit(root.get("unit", "millimeter"))
        )
        application = root.find("core:metadata[@name='Application']", namespace)
        return Project3MF(
            file_path=path,
            unit=Project3MFUnit(root.get("unit", "millimeter")),
            application=application.text if application is not None else None,
            objects=objects,
            instances=instances,
            plates=read_plates(archive, instances),
        )

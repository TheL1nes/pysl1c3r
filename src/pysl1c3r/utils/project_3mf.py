import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import NoReturn
from xml.etree import ElementTree
from zipfile import ZipFile

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFBaseMaterial,
    Project3MFBaseMaterialGroup,
    Project3MFColorGroup,
    Project3MFComponent,
    Project3MFInstance,
    Project3MFMaterialConfiguration,
    Project3MFMaterialSlot,
    Project3MFObject,
    Project3MFObjectMetadata,
    Project3MFPart,
    Project3MFPartRole,
    Project3MFPartSettings,
    Project3MFPlacedObject,
    Project3MFPlate,
    Project3MFPlateInstance,
    Project3MFPlateReferenceStatus,
    Project3MFPrinter,
    Project3MFPrintSettings,
    Project3MFSettings,
    Project3MFSource,
    Project3MFTransform,
    Project3MFUnit,
)
from pysl1c3r.utils.project_3mf_estimate import read_saved_estimates
from pysl1c3r.utils.project_3mf_package import (
    archive_path,
    read_package_relationships,
    read_root_model_path,
)
from pysl1c3r.utils.project_3mf_preview import read_previews
from pysl1c3r.utils.project_3mf_xml import Safe3MFTreeBuilder

__all__ = [
    "BAMBU_PROJECT_SETTINGS_PATH",
    "inspect_3mf_structure",
    "read_3mf_material_configuration",
]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MATERIAL_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
)
PRODUCTION_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
)
BAMBU_SETTINGS_PATH = "Metadata/model_settings.config"
BAMBU_PROJECT_SETTINGS_PATH = "Metadata/project_settings.config"
PRUSA_SETTINGS_PATH = "Metadata/Slic3r_PE_model.config"
PRUSA_PROJECT_SETTINGS_PATH = "Metadata/Slic3r_PE.config"
XML_SIZE_LIMIT = 64 * 1024 * 1024
MODEL_XML_TOTAL_SIZE_LIMIT = 512 * 1024 * 1024
MODEL_STRUCTURE_ELEMENT_LIMIT = 100_000
MODEL_STRUCTURE_TEXT_LIMIT = 16 * 1024 * 1024
MODEL_PLACEMENT_LIMIT = 100_000
PART_ROLES = {
    Project3MFSource.BAMBU_COMPATIBLE: {
        "normal_part": Project3MFPartRole.MODEL,
        "negative_part": Project3MFPartRole.NEGATIVE,
        "modifier_part": Project3MFPartRole.MODIFIER,
        "support_enforcer": Project3MFPartRole.SUPPORT_ENFORCER,
        "support_blocker": Project3MFPartRole.SUPPORT_BLOCKER,
    },
    Project3MFSource.PRUSA: {
        "ModelPart": Project3MFPartRole.MODEL,
        "NegativeVolume": Project3MFPartRole.NEGATIVE,
        "ParameterModifier": Project3MFPartRole.MODIFIER,
        "SupportEnforcer": Project3MFPartRole.SUPPORT_ENFORCER,
        "SupportBlocker": Project3MFPartRole.SUPPORT_BLOCKER,
        "0": Project3MFPartRole.MODEL,
        "1": Project3MFPartRole.MODIFIER,
    },
}
UNIT_IN_MM = {
    Project3MFUnit.MICRON: 0.001,
    Project3MFUnit.MILLIMETER: 1.0,
    Project3MFUnit.CENTIMETER: 10.0,
    Project3MFUnit.INCH: 25.4,
    Project3MFUnit.FOOT: 304.8,
    Project3MFUnit.METER: 1000.0,
}


@dataclass
class ModelStructureBudget:
    element_count: int = 0
    text_length: int = 0
    model_bytes: int = 0


class ModelStructureBuilder:
    def __init__(self, budget: ModelStructureBudget) -> None:
        self.builder = ElementTree.TreeBuilder()
        self.budget = budget
        self.skipped_depth = 0

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        if self.skipped_depth or tag in (
            f"{{{CORE_NAMESPACE}}}vertex",
            f"{{{CORE_NAMESPACE}}}triangle",
        ):
            self.skipped_depth += 1
            return
        self.budget.element_count += 1
        if self.budget.element_count > MODEL_STRUCTURE_ELEMENT_LIMIT:
            raise ValueError("3MF model structure contains too many elements")
        self.budget.text_length += len(tag) + sum(
            len(name) + len(value) for name, value in attrs.items()
        )
        if self.budget.text_length > MODEL_STRUCTURE_TEXT_LIMIT:
            raise ValueError("3MF model structure contains too much text")
        self.builder.start(tag, attrs)

    def end(self, tag: str) -> None:
        if self.skipped_depth:
            self.skipped_depth -= 1
            return
        self.builder.end(tag)

    def data(self, data: str) -> None:
        if not self.skipped_depth:
            self.budget.text_length += len(data)
            if self.budget.text_length > MODEL_STRUCTURE_TEXT_LIMIT:
                raise ValueError("3MF model structure contains too much text")
            self.builder.data(data)

    def close(self) -> ElementTree.Element:
        return self.builder.close()

    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")


def read_xml(
    archive: ZipFile,
    path: str,
    *,
    model: bool = False,
    budget: ModelStructureBudget | None = None,
) -> ElementTree.Element:
    info = archive.getinfo(path)
    if not model and info.file_size > XML_SIZE_LIMIT:
        raise ValueError(f"3MF XML entry exceeds size limit: {path}")
    if model:
        budget = budget or ModelStructureBudget()
        budget.model_bytes += info.file_size
        if budget.model_bytes > MODEL_XML_TOTAL_SIZE_LIMIT:
            raise ValueError("3MF model XML exceeds total size limit")
        with archive.open(info) as stream:
            parser = ElementTree.XMLParser(target=ModelStructureBuilder(budget))
            return ElementTree.parse(stream, parser=parser).getroot()
    with archive.open(info) as stream:
        parser = ElementTree.XMLParser(target=Safe3MFTreeBuilder())
        return ElementTree.parse(stream, parser=parser).getroot()


def transform_from_xml(value: str | None) -> Project3MFTransform:
    if value is None:
        return Project3MFTransform()
    values = value.split()
    if len(values) != 12:
        raise ValueError("3MF transform must contain 12 values")
    return Project3MFTransform.model_validate({"values": values})


def metadata_values(element: ElementTree.Element) -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for entry in element.findall("metadata"):
        key = entry.get("key")
        if key is None:
            continue
        if key in result:
            raise ValueError(f"Duplicate 3MF metadata key: {key}")
        result[key] = entry.get("value")
    return result


def unique_json_object[T](pairs: list[tuple[str, T]]) -> dict[str, T]:
    result: dict[str, T] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate 3MF JSON key: {key}")
        result[key] = value
    return result


def reject_json_constant(value: str) -> NoReturn:
    raise ValueError(f"Invalid 3MF JSON constant: {value}")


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
        metadata = metadata_values(plate)
        instances = []
        for instance in plate.findall("model_instance"):
            values = metadata_values(instance)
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
                    "thumbnail_path": metadata.get("thumbnail_file") or None,
                    "instances": instances,
                }
            )
        )
    return plates


def slot_value[T](values: list[T], index: int) -> T | None:
    return values[index] if index < len(values) else None


def read_3mf_material_configuration(
    path: Path, *, overridden: set[str] | None = None
) -> Project3MFMaterialConfiguration | None:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if names.count(BAMBU_PROJECT_SETTINGS_PATH) > 1:
            raise ValueError("3MF archive contains duplicate project settings")
        if BAMBU_PROJECT_SETTINGS_PATH not in names:
            return None
        info = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
        if info.file_size > XML_SIZE_LIMIT:
            raise ValueError("3MF project settings exceed size limit")
        data = json.loads(
            archive.read(info),
            object_pairs_hook=unique_json_object,
            parse_constant=reject_json_constant,
        )
        if overridden and isinstance(data, dict):
            for name in overridden:
                data.pop(name, None)
    return Project3MFMaterialConfiguration.model_validate(data)


def read_bambu_project_settings(
    archive: ZipFile,
) -> tuple[
    Project3MFPrinter | None,
    list[Project3MFMaterialSlot] | None,
    Project3MFPrintSettings | None,
    list[str] | None,
]:
    if BAMBU_PROJECT_SETTINGS_PATH not in archive.namelist():
        return None, None, None, None
    info = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
    if info.file_size > XML_SIZE_LIMIT:
        raise ValueError("3MF project settings exceed size limit")
    data = json.loads(
        archive.read(info),
        object_pairs_hook=unique_json_object,
        parse_constant=reject_json_constant,
    )
    settings = Project3MFSettings.model_validate(data)
    keys = sorted(data)
    del data
    printer, slots = project_settings_result(
        settings, Project3MFSource.BAMBU_COMPATIBLE
    )
    print_fields = {
        "layer_height",
        "initial_layer_print_height",
        "wall_loops",
        "top_shell_layers",
        "bottom_shell_layers",
        "top_shell_thickness",
        "bottom_shell_thickness",
        "sparse_infill_density",
        "wall_generator",
    }
    if not settings.model_fields_set & print_fields:
        return printer, slots, None, keys
    print_settings = Project3MFPrintSettings(
        layer_height_mm=settings.layer_height,
        first_layer_height_mm=settings.initial_layer_print_height,
        perimeters=settings.wall_loops,
        top_solid_layers=settings.top_shell_layers,
        bottom_solid_layers=settings.bottom_shell_layers,
        top_solid_min_thickness_mm=settings.top_shell_thickness,
        bottom_solid_min_thickness_mm=settings.bottom_shell_thickness,
        fill_density_percent=settings.sparse_infill_density,
        perimeter_generator=settings.wall_generator,
    )
    return printer, slots, print_settings, keys


def project_settings_result(
    settings: Project3MFSettings, source: Project3MFSource
) -> tuple[Project3MFPrinter | None, list[Project3MFMaterialSlot] | None]:
    printer = None
    bed_points = settings.printable_area or (
        settings.bed_shape.split(",") if settings.bed_shape else []
    )
    if (
        settings.printer_model
        or settings.printer_settings_id
        or settings.nozzle_diameter
        or bed_points
    ):
        printer = Project3MFPrinter(
            source=source,
            model=settings.printer_model or None,
            profile=settings.printer_settings_id or None,
            nozzle_diameters_mm=settings.nozzle_diameter,
            bed_shape_mm=[
                (float(x), float(y))
                for x, y in (point.split("x") for point in bed_points)
            ]
            if bed_points
            else None,
        )
    slot_fields = {
        "filament_colour",
        "filament_type",
        "filament_vendor",
        "filament_settings_id",
        "filament_ids",
        "filament_density",
        "filament_diameter",
    }
    if not (settings.model_fields_set & slot_fields):
        return printer, None
    count = max(
        len(settings.filament_colour),
        len(settings.filament_type),
        len(settings.filament_vendor),
        len(settings.filament_settings_id),
        len(settings.filament_ids),
        len(settings.filament_density),
        len(settings.filament_diameter),
    )
    slots = [
        Project3MFMaterialSlot(
            source=source,
            slot=index + 1,
            color=slot_value(settings.filament_colour, index),
            material=slot_value(settings.filament_type, index),
            manufacturer=slot_value(settings.filament_vendor, index),
            profile=slot_value(settings.filament_settings_id, index),
            filament_id=slot_value(settings.filament_ids, index),
            density_g_cm3=slot_value(settings.filament_density, index),
            diameter_mm=slot_value(settings.filament_diameter, index),
        )
        for index in range(count)
    ]
    return printer, slots


def parse_prusa_quoted(value: str, index: int) -> tuple[str, int]:
    chars: list[str] = []
    index += 1
    while index < len(value) and value[index] != '"':
        char = value[index]
        if char == "\\":
            index += 1
            if index == len(value):
                raise ValueError("Invalid escaped Prusa configuration value")
            char = {"n": "\n", "r": "\r"}.get(value[index], value[index])
        chars.append(char)
        index += 1
    if index == len(value):
        raise ValueError("Unterminated Prusa configuration value")
    return "".join(chars), index + 1


def parse_prusa_strings(value: str) -> list[str]:
    result: list[str] = []
    index = 0
    while index < len(value):
        while index < len(value) and value[index] in " \t":
            index += 1
        if index == len(value):
            break
        if value[index] == '"':
            part, index = parse_prusa_quoted(value, index)
            while index < len(value) and value[index] in " \t":
                index += 1
            if index < len(value) and value[index] != ";":
                raise ValueError("Invalid Prusa configuration value separator")
        else:
            end = value.find(";", index)
            end = len(value) if end < 0 else end
            part, index = value[index:end], end
        result.append(part)
        if index < len(value):
            index += 1
            if index == len(value):
                result.append("")
    return result


def parse_prusa_scalar(value: str) -> str:
    chars = iter(value)
    result: list[str] = []
    for char in chars:
        if char == "\\":
            escaped = next(chars, None)
            if escaped is None:
                raise ValueError("Invalid escaped Prusa configuration value")
            char = {"n": "\n", "r": "\r"}.get(escaped, escaped)
        result.append(char)
    return "".join(result)


def read_prusa_project_settings(
    archive: ZipFile,
) -> tuple[
    Project3MFPrinter | None, list[Project3MFMaterialSlot] | None, str | None
]:
    if PRUSA_PROJECT_SETTINGS_PATH not in archive.namelist():
        return None, None, None
    info = archive.getinfo(PRUSA_PROJECT_SETTINGS_PATH)
    if info.file_size > XML_SIZE_LIMIT:
        raise ValueError("3MF project settings exceed size limit")
    scalar_fields = {
        "printer_model",
        "printer_settings_id",
        "filament_vendor",
        "bed_shape",
    }
    vector_fields = {"filament_colour", "filament_type", "filament_settings_id"}
    numeric_fields = {
        "filament_density",
        "filament_diameter",
        "nozzle_diameter",
    }
    data: dict[str, str | list[str]] = {}
    vendor: str | None = None
    for line in archive.read(info).decode("utf-8-sig").splitlines():
        if not line.startswith("; "):
            continue
        key, separator, value = line[2:].partition(" = ")
        if (
            not separator
            or key not in scalar_fields | vector_fields | numeric_fields
        ):
            continue
        if key in data or (key == "filament_vendor" and vendor is not None):
            raise ValueError(f"Duplicate Prusa project setting: {key}")
        if key == "filament_vendor":
            vendor = parse_prusa_scalar(value)
        elif key in vector_fields:
            data[key] = parse_prusa_strings(value)
        elif key in numeric_fields:
            data[key] = value.split(",") if value else []
        else:
            data[key] = parse_prusa_scalar(value)
    settings = Project3MFSettings.model_validate(data)
    printer, slots = project_settings_result(settings, Project3MFSource.PRUSA)
    return printer, slots, vendor or None


def prusa_part_role(
    part: ElementTree.Element, default: Project3MFPartRole | None
) -> Project3MFPartRole | None:
    role = default
    for entry in part.findall("metadata"):
        key, value = entry.get("key"), entry.get("value")
        if key == "volume_type":
            role = (
                PART_ROLES[Project3MFSource.PRUSA].get(value) if value else None
            )
        elif key == "modifier" and value == "1":
            role = Project3MFPartRole.MODIFIER
    return role


BAMBU_PART_SPEEDS = {
    "inner_wall_speed": "perimeter_speed",
    "outer_wall_speed": "external_perimeter_speed",
    "sparse_infill_speed": "infill_speed",
    "internal_solid_infill_speed": "solid_infill_speed",
    "top_surface_speed": "top_solid_infill_speed",
}
PRUSA_PART_SPEEDS = {name: name for name in BAMBU_PART_SPEEDS.values()}
BAMBU_FLOAT_PREFIX = re.compile(
    r"^\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)(?=,|%|\s*$)"
)


def read_part_settings(
    values: dict[str, str | None], source: Project3MFSource
) -> Project3MFPartSettings | None:
    keys = (
        BAMBU_PART_SPEEDS
        if source == Project3MFSource.BAMBU_COMPATIBLE
        else PRUSA_PART_SPEEDS
    )
    settings: dict[str, str] = {}
    for original, target in keys.items():
        if original not in values:
            continue
        value = values[original]
        if value is None:
            raise ValueError(f"Missing 3MF part setting: {original}")
        if source == Project3MFSource.BAMBU_COMPATIBLE:
            match = BAMBU_FLOAT_PREFIX.match(value)
            if match is None:
                raise ValueError(f"Invalid 3MF part setting: {original}")
            value = match.group(1)
        settings[target] = value
    return Project3MFPartSettings.model_validate(settings) if settings else None


def read_object_metadata(
    archive: ZipFile, objects: list[Project3MFObject], root_model_path: str
) -> None:
    names = archive.namelist()
    model_objects = {
        item.object_id: item
        for item in objects
        if item.model_path == root_model_path
    }
    for path, source in (
        (BAMBU_SETTINGS_PATH, Project3MFSource.BAMBU_COMPATIBLE),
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
            metadata = metadata_values(item)
            parts = []
            known_part_keys = {"name", "extruder", "matrix"}
            if source == Project3MFSource.PRUSA:
                known_part_keys.update(
                    {"volume_type", "modifier", *PRUSA_PART_SPEEDS}
                )
            else:
                known_part_keys.update(BAMBU_PART_SPEEDS)
            for part in list(item.findall("part")) + list(
                item.findall("volume")
            ):
                values = metadata_values(part)
                matrix = values.get("matrix")
                kind = part.get("subtype") or values.get("volume_type")
                role = (
                    PART_ROLES[source].get(kind) if kind is not None else None
                )
                if source == Project3MFSource.PRUSA:
                    role = prusa_part_role(part, role)
                parts.append(
                    Project3MFPart.model_validate(
                        {
                            "part_id": part.get("id"),
                            "name": values.get("name"),
                            "declared_extruder": values.get("extruder") or None,
                            "kind": kind,
                            "role": role,
                            "settings": read_part_settings(values, source),
                            "other_metadata_keys": sorted(
                                key
                                for key in values
                                if key is not None
                                and key not in known_part_keys
                            ),
                            "first_triangle": part.get("firstid"),
                            "last_triangle": part.get("lastid"),
                            "volume_matrix": matrix.split()
                            if matrix is not None
                            else None,
                        }
                    )
                )
            model_objects[object_id].slicer_metadata.append(
                Project3MFObjectMetadata.model_validate(
                    {
                        "source": source,
                        "name": metadata.get("name"),
                        "settings": read_part_settings(metadata, source),
                        "other_metadata_keys": sorted(
                            key
                            for key in metadata
                            if key is not None
                            and key not in {"name", "extruder"}
                            and key
                            not in (
                                BAMBU_PART_SPEEDS
                                if source == Project3MFSource.BAMBU_COMPATIBLE
                                else PRUSA_PART_SPEEDS
                            )
                        ),
                        "declared_extruder": metadata.get("extruder") or None,
                        "parts": parts,
                    }
                )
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


def read_models(
    archive: ZipFile,
    root: ElementTree.Element,
    root_model_path: str,
    budget: ModelStructureBudget,
) -> tuple[
    list[Project3MFObject],
    list[Project3MFInstance],
    list[Project3MFBaseMaterialGroup],
    list[Project3MFColorGroup],
]:
    names = set(archive.namelist())
    namespace = {"core": CORE_NAMESPACE}
    objects: list[Project3MFObject] = []
    instances: list[Project3MFInstance] = []
    material_groups: list[Project3MFBaseMaterialGroup] = []
    color_groups: list[Project3MFColorGroup] = []
    pending = [root_model_path]
    visited: set[str] = set()
    for item in root.findall("core:build/core:item", namespace):
        target = item.get(f"{{{PRODUCTION_NAMESPACE}}}path")
        target = archive_path(target) if target else root_model_path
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
            if model_path == root_model_path
            else read_xml(archive, model_path, model=True, budget=budget)
        )
        if model.tag != f"{{{CORE_NAMESPACE}}}model":
            raise ValueError("Invalid 3MF model namespace")
        material_groups.extend(read_base_materials(model, model_path))
        color_groups.extend(read_color_groups(model, model_path))
        for item in model.findall("core:resources/core:object", namespace):
            components = []
            for component in item.findall(
                "core:components/core:component", namespace
            ):
                target = component.get(f"{{{PRODUCTION_NAMESPACE}}}path")
                target = archive_path(target) if target else model_path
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
                        "object_type": item.get("type", "model"),
                        "thumbnail_path": item.get("thumbnail"),
                        "property_group_id": item.get("pid"),
                        "property_index": item.get("pindex"),
                        "components": components,
                    }
                )
            )
    validate_model_references(objects, instances)
    resource_ids = [(item.model_path, item.object_id) for item in objects]
    resource_ids.extend(
        (item.model_path, item.group_id) for item in material_groups
    )
    resource_ids.extend(
        (item.model_path, item.group_id) for item in color_groups
    )
    if len(resource_ids) != len(set(resource_ids)):
        raise ValueError("Duplicate 3MF resource identifier within a model")
    return objects, instances, material_groups, color_groups


def validate_model_references(
    objects: list[Project3MFObject], instances: list[Project3MFInstance]
) -> None:
    object_ids = {(item.model_path, item.object_id) for item in objects}
    if len(object_ids) != len(objects):
        raise ValueError("Duplicate 3MF object identifier within a model")
    for instance in instances:
        if (instance.model_path, instance.object_id) not in object_ids:
            raise ValueError(f"Missing 3MF build object: {instance.object_id}")
    for item in objects:
        for component in item.components:
            if (component.model_path, component.object_id) not in object_ids:
                raise ValueError(
                    f"Missing 3MF component object: {component.object_id}"
                )
    validate_component_cycles(objects)


def validate_component_cycles(objects: list[Project3MFObject]) -> None:
    index = {(item.model_path, item.object_id): item for item in objects}
    visited: set[tuple[str, int]] = set()
    active: set[tuple[str, int]] = set()
    for start in index:
        if start in visited:
            continue
        pending = [(start, False)]
        while pending:
            key, leaving = pending.pop()
            if leaving:
                active.remove(key)
                visited.add(key)
            elif key in visited:
                continue
            elif key in active:
                raise ValueError(f"Cyclic 3MF components: {key[1]}")
            else:
                active.add(key)
                pending.append((key, True))
                pending.extend(
                    ((component.model_path, component.object_id), False)
                    for component in index[key].components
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
            tuple[
                str,
                int,
                Project3MFTransform,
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
                (),
            )
        ]
        while pending:
            placement_count += 1
            if placement_count > MODEL_PLACEMENT_LIMIT:
                raise ValueError("3MF component placement limit exceeded")
            path, object_id, transform, component_indices = pending.pop()
            key = (path, object_id)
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
            if (
                placement_count + len(pending) + len(obj.components)
                > MODEL_PLACEMENT_LIMIT
            ):
                raise ValueError("3MF component placement limit exceeded")
            for component_index in range(len(obj.components) - 1, -1, -1):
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
                        (*component_indices, component_index),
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
        relationships = read_package_relationships(archive)
        root_model_path = read_root_model_path(relationships)
        if root_model_path not in names:
            raise ValueError(f"Missing 3MF root model: {root_model_path}")
        budget = ModelStructureBudget()
        root = read_xml(archive, root_model_path, model=True, budget=budget)
        namespace = {"core": CORE_NAMESPACE}
        objects, instances, material_groups, color_groups = read_models(
            archive, root, root_model_path, budget
        )
        read_object_metadata(archive, objects, root_model_path)
        resolve_placements(
            objects, instances, Project3MFUnit(root.get("unit", "millimeter"))
        )
        application = root.find("core:metadata[@name='Application']", namespace)
        bambu_printer, bambu_slots, bambu_print_settings, bambu_setting_keys = (
            read_bambu_project_settings(archive)
        )
        prusa_printer, prusa_slots, prusa_vendor = read_prusa_project_settings(
            archive
        )
        printers = [
            item for item in (bambu_printer, prusa_printer) if item is not None
        ]
        material_slots = None
        if bambu_slots is not None or prusa_slots is not None:
            material_slots = (bambu_slots or []) + (prusa_slots or [])
        plates = read_plates(archive, instances)
        previews = read_previews(archive, objects, plates, relationships)
        return Project3MF(
            file_path=path,
            root_model_path=root_model_path,
            unit=Project3MFUnit(root.get("unit", "millimeter")),
            application=application.text if application is not None else None,
            printers=printers,
            prusa_filament_vendor=prusa_vendor,
            material_slots=material_slots,
            print_settings=bambu_print_settings,
            project_setting_keys=bambu_setting_keys,
            previews=previews,
            saved_estimates=read_saved_estimates(archive),
            base_material_groups=material_groups,
            color_groups=color_groups,
            objects=objects,
            instances=instances,
            plates=plates,
        )

from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFBaseMaterialGroup,
    Project3MFColorGroup,
    Project3MFComponent,
    Project3MFInstance,
    Project3MFObject,
    Project3MFPlate,
    Project3MFPlateInstance,
    Project3MFPlateReferenceStatus,
    Project3MFSource,
    Project3MFTransform,
    Project3MFUnit,
)
from pysl1c3r.utils.project_3mf.archive import validate_3mf_archive
from pysl1c3r.utils.project_3mf.estimate import read_saved_estimates
from pysl1c3r.utils.project_3mf.materials import (
    read_base_materials,
    read_color_groups,
)
from pysl1c3r.utils.project_3mf.object_metadata import read_object_metadata
from pysl1c3r.utils.project_3mf.preview import read_previews
from pysl1c3r.utils.project_3mf.settings import (
    BAMBU_PROJECT_SETTINGS_PATH,
    PRUSA_PROJECT_SETTINGS_PATH,
    read_bambu_project_settings,
    read_prusa_project_settings,
)
from pysl1c3r.utils.project_3mf.xml import read_xml

from .placement import resolve_placements, validate_model_references

__all__ = ["inspect_3mf_structure"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
)
MODEL_PATH = "3D/3dmodel.model"
BAMBU_SETTINGS_PATH = "Metadata/model_settings.config"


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
                    "thumbnail_path": metadata.get("thumbnail_file") or None,
                    "instances": instances,
                }
            )
        )
    return plates


def read_models(
    archive: ZipFile, root: ElementTree.Element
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
        material_groups.extend(read_base_materials(model, model_path))
        color_groups.extend(read_color_groups(model, model_path))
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


def inspect_3mf_structure(path: Path) -> Project3MF:
    with ZipFile(path) as archive:
        validate_3mf_archive(archive)
        root = read_xml(archive, MODEL_PATH, model=True)
        namespace = {"core": CORE_NAMESPACE}
        objects, instances, material_groups, color_groups = read_models(
            archive, root
        )
        read_object_metadata(archive, objects)
        resolve_placements(
            objects, instances, Project3MFUnit(root.get("unit", "millimeter"))
        )
        application = root.find("core:metadata[@name='Application']", namespace)
        orca_version = root.find("core:metadata[@name='OrcaSlicer']", namespace)
        bambu_printer, bambu_slots = read_bambu_project_settings(archive)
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
        previews = read_previews(archive, objects, plates)
        return Project3MF(
            file_path=path,
            unit=Project3MFUnit(root.get("unit", "millimeter")),
            application=application.text if application is not None else None,
            orca_slicer_version=(
                orca_version.text if orca_version is not None else None
            ),
            settings_sources=[
                source
                for path, source in (
                    (
                        BAMBU_PROJECT_SETTINGS_PATH,
                        Project3MFSource.BAMBU_COMPATIBLE,
                    ),
                    (PRUSA_PROJECT_SETTINGS_PATH, Project3MFSource.PRUSA),
                )
                if path in archive.namelist()
            ],
            printers=printers,
            prusa_filament_vendor=prusa_vendor,
            material_slots=material_slots,
            previews=previews,
            saved_estimates=read_saved_estimates(archive),
            base_material_groups=material_groups,
            color_groups=color_groups,
            objects=objects,
            instances=instances,
            plates=plates,
        )

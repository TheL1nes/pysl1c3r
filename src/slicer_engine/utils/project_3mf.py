from pathlib import Path, PurePosixPath
from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFComponent,
    Project3MFInstance,
    Project3MFObject,
    Project3MFPlate,
    Project3MFPlateInstance,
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
XML_SIZE_LIMIT = 64 * 1024 * 1024


def read_xml(archive: ZipFile, path: str) -> ElementTree.Element:
    info = archive.getinfo(path)
    if info.file_size > XML_SIZE_LIMIT:
        raise ValueError(f"3MF XML entry exceeds size limit: {path}")
    with archive.open(info) as stream:
        return ElementTree.parse(stream).getroot()


def transform_from_xml(value: str | None) -> Project3MFTransform:
    if value is None:
        return Project3MFTransform()
    values = value.split()
    if len(values) != 12:
        raise ValueError("3MF transform must contain 12 values")
    return Project3MFTransform.model_validate({"values": values})


def read_plates(archive: ZipFile) -> list[Project3MFPlate] | None:
    if BAMBU_SETTINGS_PATH not in archive.namelist():
        return None
    root = read_xml(archive, BAMBU_SETTINGS_PATH)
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
            instances.append(Project3MFPlateInstance.model_validate(values))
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


def inspect_3mf_structure(path: Path) -> Project3MF:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("3MF archive contains duplicate paths")
        for name in names:
            parts = PurePosixPath(name)
            if parts.is_absolute() or ".." in parts.parts or "\\" in name:
                raise ValueError(f"Unsafe 3MF archive path: {name}")
        root = read_xml(archive, MODEL_PATH)
        if root.tag != f"{{{CORE_NAMESPACE}}}model":
            raise ValueError("Invalid 3MF model namespace")
        namespace = {"core": CORE_NAMESPACE}
        objects = []
        for item in root.findall("core:resources/core:object", namespace):
            components = []
            for component in item.findall(
                "core:components/core:component", namespace
            ):
                model_path = component.get(f"{{{PRODUCTION_NAMESPACE}}}path")
                model_path = (
                    model_path.lstrip("/") if model_path else MODEL_PATH
                )
                if model_path not in names:
                    raise ValueError(
                        f"Missing 3MF component model: {model_path}"
                    )
                components.append(
                    Project3MFComponent.model_validate(
                        {
                            "object_id": component.get("objectid"),
                            "model_path": model_path,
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
                        "model_path": MODEL_PATH,
                        "components": components,
                    }
                )
            )
        instances = [
            Project3MFInstance.model_validate(
                {
                    "object_id": item.get("objectid"),
                    "transform": transform_from_xml(item.get("transform")),
                    "printable": item.get("printable", "1"),
                }
            )
            for item in root.findall("core:build/core:item", namespace)
        ]
        application = root.find("core:metadata[@name='Application']", namespace)
        return Project3MF(
            file_path=path,
            unit=Project3MFUnit(root.get("unit", "millimeter")),
            application=application.text if application is not None else None,
            objects=objects,
            instances=instances,
            plates=read_plates(archive),
        )

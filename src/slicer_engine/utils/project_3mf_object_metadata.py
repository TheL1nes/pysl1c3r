from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFObject,
    Project3MFObjectMetadata,
    Project3MFPart,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf_xml import read_xml

__all__ = ["read_object_metadata"]

MODEL_PATH = "3D/3dmodel.model"
BAMBU_SETTINGS_PATH = "Metadata/model_settings.config"
PRUSA_SETTINGS_PATH = "Metadata/Slic3r_PE_model.config"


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
                            "declared_extruder": values.get("extruder") or None,
                            "kind": part.get("subtype")
                            or values.get("volume_type"),
                            "first_triangle": part.get("firstid"),
                            "last_triangle": part.get("lastid"),
                        }
                    )
                )
            model_objects[object_id].slicer_metadata.append(
                Project3MFObjectMetadata.model_validate(
                    {
                        "source": source,
                        "name": metadata.get("name"),
                        "declared_extruder": metadata.get("extruder") or None,
                        "parts": parts,
                    }
                )
            )

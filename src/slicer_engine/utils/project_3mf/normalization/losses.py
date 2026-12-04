from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFMetadataLoss,
    Project3MFPlateMetadataLoss,
    Project3MFPropertyLoss,
)
from slicer_engine.utils.project_3mf.inspection import BAMBU_SETTINGS_PATH
from slicer_engine.utils.project_3mf.xml import read_xml

__all__ = ["merge_property_losses", "metadata_losses"]


def merge_property_losses(
    collected: dict[tuple[str, int], Project3MFPropertyLoss],
    losses: list[Project3MFPropertyLoss],
) -> None:
    for loss in losses:
        key = (loss.model_path, loss.object_id)
        previous = collected.get(key)
        if previous is None:
            collected[key] = loss
        else:
            previous.object_defaults |= loss.object_defaults
            previous.triangle_overrides |= loss.triangle_overrides
            previous.face_properties |= loss.face_properties


def omitted_keys(
    node: ElementTree.Element,
    retained: set[str],
    children: set[str],
    attributes: set[str],
) -> list[str]:
    keys = {f"@{name}" for name in node.attrib if name not in attributes}
    for metadata in node.findall("metadata"):
        key = metadata.get("key")
        if key is not None and key not in retained:
            keys.add(key)
        keys.update(
            f"metadata/@{name}"
            for name in metadata.attrib
            if name not in {"key", "value"}
        )
    keys.update(
        f"element:{child.tag}" for child in node if child.tag not in children
    )
    return sorted(keys)


def metadata_losses(
    archive: ZipFile,
) -> tuple[list[Project3MFMetadataLoss], list[Project3MFPlateMetadataLoss]]:
    if BAMBU_SETTINGS_PATH not in archive.namelist():
        return [], []
    root = read_xml(archive, BAMBU_SETTINGS_PATH)
    losses = []
    for obj in root.findall("object"):
        object_id = int(obj.attrib["id"])
        keys = omitted_keys(
            obj, {"name", "extruder"}, {"metadata", "part"}, {"id"}
        )
        if keys:
            losses.append(
                Project3MFMetadataLoss(object_id=object_id, keys=keys)
            )
        for index, part in enumerate(obj.findall("part")):
            keys = omitted_keys(
                part,
                {"name", "extruder"},
                {"metadata"},
                {"id", "subtype", "firstid", "lastid"},
            )
            if keys:
                part_id = part.get("id")
                losses.append(
                    Project3MFMetadataLoss(
                        object_id=object_id,
                        part_index=index,
                        part_id=int(part_id) if part_id is not None else None,
                        keys=keys,
                    )
                )
    plate_losses = []
    for plate in root.findall("plate"):
        keys = set(
            omitted_keys(
                plate, {"plater_id"}, {"metadata", "model_instance"}, set()
            )
        )
        for instance in plate.findall("model_instance"):
            keys.update(
                f"model_instance/{key}"
                for key in omitted_keys(
                    instance, {"object_id", "instance_id"}, {"metadata"}, set()
                )
            )
        if keys:
            plate_id = next(
                item.attrib["value"]
                for item in reversed(plate.findall("metadata"))
                if item.get("key") == "plater_id"
            )
            plate_losses.append(
                Project3MFPlateMetadataLoss.model_validate(
                    {"plate_id": plate_id, "keys": sorted(keys)}
                )
            )
    return losses, plate_losses

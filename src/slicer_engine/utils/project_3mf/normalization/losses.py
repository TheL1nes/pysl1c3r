from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFMetadataLoss,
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


def omitted_keys(node: ElementTree.Element, retained: set[str]) -> list[str]:
    keys: set[str] = set()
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
        f"element:{child.tag}"
        for child in node
        if child.tag not in {"metadata", "part"}
    )
    return sorted(keys)


def metadata_losses(archive: ZipFile) -> list[Project3MFMetadataLoss]:
    if BAMBU_SETTINGS_PATH not in archive.namelist():
        return []
    root = read_xml(archive, BAMBU_SETTINGS_PATH)
    losses = []
    for obj in root.findall("object"):
        object_id = int(obj.attrib["id"])
        keys = omitted_keys(obj, {"name", "extruder"})
        if keys:
            losses.append(
                Project3MFMetadataLoss(object_id=object_id, keys=keys)
            )
        for index, part in enumerate(obj.findall("part")):
            keys = omitted_keys(part, {"name", "extruder"})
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
    return losses

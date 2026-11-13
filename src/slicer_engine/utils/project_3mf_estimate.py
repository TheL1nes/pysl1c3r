from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFSavedEstimate,
    Project3MFSavedMaterial,
)
from slicer_engine.utils.project_3mf_xml import Safe3MFTreeBuilder

__all__ = ["read_saved_estimates"]

SLICE_INFO_PATH = "Metadata/slice_info.config"
SLICE_INFO_SIZE_LIMIT = 64 * 1024 * 1024


def read_saved_estimates(
    archive: ZipFile,
) -> list[Project3MFSavedEstimate] | None:
    if SLICE_INFO_PATH not in archive.namelist():
        return None
    info = archive.getinfo(SLICE_INFO_PATH)
    if info.file_size > SLICE_INFO_SIZE_LIMIT:
        raise ValueError("3MF slice information exceeds size limit")
    with archive.open(info) as stream:
        parser = ElementTree.XMLParser(target=Safe3MFTreeBuilder())
        root = ElementTree.parse(stream, parser=parser).getroot()
    estimates = []
    seen: set[int] = set()
    for plate in root.findall("plate"):
        metadata: dict[str, str | None] = {}
        for item in plate.findall("metadata"):
            key = item.get("key")
            if key is None:
                continue
            if key in metadata:
                raise ValueError(f"Duplicate 3MF slice metadata key: {key}")
            metadata[key] = item.get("value")
        materials = [
            Project3MFSavedMaterial.model_validate(
                {
                    "slot": item.get("id"),
                    "length_m": item.get("used_m") or None,
                    "material_g": item.get("used_g") or None,
                }
            )
            for item in plate.findall("filament")
        ]
        estimate = Project3MFSavedEstimate.model_validate(
            {
                "plate_id": metadata.get("index"),
                "estimated_print_time": metadata.get("prediction") or None,
                "material_g": metadata.get("weight") or None,
                "materials": materials,
            }
        )
        if estimate.plate_id in seen:
            raise ValueError(f"Duplicate 3MF slice plate: {estimate.plate_id}")
        seen.add(estimate.plate_id)
        estimates.append(estimate)
    return estimates

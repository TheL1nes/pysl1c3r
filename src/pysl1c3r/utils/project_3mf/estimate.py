from copy import copy
from os import link
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFSavedEstimate,
    Project3MFSavedMaterial,
    Project3MFSource,
)
from pysl1c3r.utils.project_3mf.archive import validate_3mf_archive

__all__ = ["read_saved_estimates", "write_saved_estimates"]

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
        root = ElementTree.parse(stream).getroot()
    if root.tag != "config":
        raise ValueError("Invalid 3MF slice information")
    estimates = []
    seen: set[int] = set()
    for plate in root.findall("plate"):
        for key in ("index", "prediction", "weight"):
            if len(plate.findall(f"metadata[@key='{key}']")) > 1:
                raise ValueError(f"Duplicate 3MF slice metadata: {key}")
        metadata = {
            item.get("key"): item.get("value")
            for item in plate.findall("metadata")
        }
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
        if len({item.slot for item in materials}) != len(materials):
            raise ValueError("Duplicate 3MF filament slot")
        estimate = Project3MFSavedEstimate.model_validate(
            {
                "plate_id": metadata.get("index"),
                "estimated_print_time": metadata.get("prediction") or None,
                "material_g": metadata.get("weight") or None,
                "materials": materials,
                "warnings": [
                    {
                        "source": "slice_info",
                        "plate_id": metadata.get("index"),
                        "code": warning.get("error_code"),
                        "level": warning.get("level"),
                        "message": warning.get("msg"),
                    }
                    for warning in plate.findall("warning")
                ],
            }
        )
        if estimate.plate_id in seen:
            raise ValueError(f"Duplicate 3MF slice plate: {estimate.plate_id}")
        seen.add(estimate.plate_id)
        estimates.append(estimate)
    return estimates


def write_saved_estimates(
    source: Path,
    estimates: list[Project3MFSavedEstimate],
    *,
    output_file_path: Path,
) -> Path:
    if output_file_path.suffix.lower() != THREE_MF_EXTENSION:
        raise ValueError("Output must be a 3MF file")
    if any(
        item.source != Project3MFSource.BAMBU_COMPATIBLE for item in estimates
    ):
        raise ValueError(
            "Saving estimates supports Orca and Bambu 3MF metadata"
        )
    ids = [item.plate_id for item in estimates]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate 3MF slice plate")
    if any(
        len({material.slot for material in item.materials})
        != len(item.materials)
        for item in estimates
    ):
        raise ValueError("Duplicate 3MF filament slot")
    with TemporaryDirectory(dir=output_file_path.parent) as directory:
        staged = Path(directory) / "estimate.3mf"
        with ZipFile(source) as original, ZipFile(staged, "w") as target:
            validate_3mf_archive(original)
            existing = read_saved_estimates(original)
            if existing is None:
                raise ValueError(
                    "3MF project has no slice information to update"
                )
            root = ElementTree.fromstring(original.read(SLICE_INFO_PATH))
            plates = {
                item.plate_id: plate
                for item, plate in zip(
                    existing, root.findall("plate"), strict=True
                )
            }
            for estimate in estimates:
                if estimate.plate_id not in plates:
                    raise ValueError(
                        f"3MF slice plate not found: {estimate.plate_id}"
                    )
                update_plate_estimate(plates[estimate.plate_id], estimate)
            target.comment = original.comment
            for info in original.infolist():
                if info.filename == SLICE_INFO_PATH:
                    target.writestr(
                        copy(info),
                        ElementTree.tostring(
                            root, encoding="utf-8", xml_declaration=True
                        ),
                    )
                else:
                    with (
                        original.open(info) as input_stream,
                        target.open(copy(info), "w") as output_stream,
                    ):
                        copyfileobj(input_stream, output_stream)
        link(staged, output_file_path)
    return output_file_path


def update_plate_estimate(
    plate: ElementTree.Element, estimate: Project3MFSavedEstimate
) -> None:
    for field, key, value in (
        ("estimated_print_time", "prediction", estimate.estimated_print_time),
        ("material_g", "weight", estimate.material_g),
    ):
        if field not in estimate.model_fields_set:
            continue
        for metadata in list(plate.findall("metadata")):
            if metadata.get("key") == key:
                plate.remove(metadata)
        if value is not None:
            ElementTree.SubElement(plate, "metadata", key=key, value=str(value))
    for material in estimate.materials:
        update_material_estimate(plate, material)


def update_material_estimate(
    plate: ElementTree.Element, material: Project3MFSavedMaterial
) -> None:
    filament = next(
        (
            item
            for item in plate.findall("filament")
            if item.get("id") == str(material.slot)
        ),
        None,
    )
    if filament is None:
        filament = ElementTree.SubElement(
            plate, "filament", id=str(material.slot)
        )
    for field, key, value in (
        ("length_m", "used_m", material.length_m),
        ("material_g", "used_g", material.material_g),
    ):
        if field not in material.model_fields_set:
            continue
        if value is None:
            filament.attrib.pop(key, None)
        else:
            filament.set(key, str(value))

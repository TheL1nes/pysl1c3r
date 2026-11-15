from pathlib import Path

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPlateReferenceStatus,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure

__all__ = [
    "PROJECT_EXTENSION",
    "OrcaPlateEmptyError",
    "OrcaPlateNotFoundError",
    "OrcaPlateReferenceError",
    "validate_orca_plate",
]

PROJECT_EXTENSION = ".3mf"


class OrcaPlateEmptyError(ValueError):
    pass


class OrcaPlateNotFoundError(ValueError):
    pass


class OrcaPlateReferenceError(ValueError):
    pass


def validate_orca_plate(file: Path, plate_id: int) -> None:
    if file.suffix.lower() != PROJECT_EXTENSION:
        raise ValueError("Plate selection requires a 3MF project")
    project = inspect_3mf_structure(file)
    matches = [
        plate for plate in project.plates or [] if plate.plate_id == plate_id
    ]
    if not matches:
        raise OrcaPlateNotFoundError(f"Plate {plate_id} not found")
    if len(matches) != 1:
        raise OrcaPlateReferenceError(f"Plate {plate_id} is ambiguous")
    plate_ids = [plate.plate_id for plate in project.plates or []]
    if sorted(plate_ids) != list(range(1, len(plate_ids) + 1)):
        raise OrcaPlateReferenceError("Plate IDs must be consecutive from 1")
    plate = matches[0]
    if not plate.instances:
        raise OrcaPlateEmptyError(f"Plate {plate_id} is empty")
    indices = {item.build_item_index for item in plate.instances}
    if any(
        item.status != Project3MFPlateReferenceStatus.RESOLVED
        for item in plate.instances
    ):
        raise OrcaPlateReferenceError("Plate has unresolved instances")
    if len(indices) != len(plate.instances):
        raise OrcaPlateReferenceError("Plate repeats a build instance")
    if any(
        item.build_item_index in indices
        for other in project.plates or []
        if other is not plate
        for item in other.instances
    ):
        raise OrcaPlateReferenceError(
            "A build instance belongs to multiple plates"
        )

from pathlib import Path
from typing import Annotated

from pydantic import Field, FilePath, validate_call

from slicer_engine.core.exceptions.common import ModelReadError
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerModelInfomation,
    OrcaSlicerPlateModelInformation,
    OrcaSlicerSlicerSettingsType,
)
from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPlateReferenceStatus,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

from . import orca

__all__ = [
    "OrcaPlateEmptyError",
    "OrcaPlateNotFoundError",
    "OrcaPlateReferenceError",
    "OrcaSlicerModelInfo",
]

PROJECT_EXTENSION = ".3mf"


class OrcaPlateEmptyError(ValueError):
    pass


class OrcaPlateNotFoundError(ValueError):
    pass


class OrcaPlateReferenceError(ValueError):
    pass


class OrcaSlicerModelInfo(
    BaseModelInfo[OrcaSlicerSlicerSettingsType, OrcaSlicerModelInfomation]
):
    @validate_call
    def info_plate(
        self,
        file: FilePath,
        *,
        plate_id: Annotated[int, Field(ge=1, le=2147483647)],
    ) -> OrcaSlicerPlateModelInformation:
        if file.suffix.lower() != PROJECT_EXTENSION:
            raise ValueError("Plate selection requires a 3MF project")
        project = inspect_3mf_structure(file)
        matches = [
            plate
            for plate in project.plates or []
            if plate.plate_id == plate_id
        ]
        if not matches:
            raise OrcaPlateNotFoundError(f"Plate {plate_id} not found")
        if len(matches) != 1:
            raise OrcaPlateReferenceError(f"Plate {plate_id} is ambiguous")
        plate_ids = [plate.plate_id for plate in project.plates or []]
        if sorted(plate_ids) != list(range(1, len(plate_ids) + 1)):
            raise OrcaPlateReferenceError(
                "Plate IDs must be consecutive from 1"
            )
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
        with native_errors(ModelReadError):
            native = orca.info_plate(str(file.resolve()), plate_id)
        info = NativeModelInfo.model_validate(native, from_attributes=True)
        return OrcaSlicerPlateModelInformation(
            filename=file.name,
            file_path=file.resolve(),
            plate_id=plate_id,
            size_x=info.max_x - info.min_x,
            size_y=info.max_y - info.min_y,
            size_z=info.max_z - info.min_z,
            **info.model_dump(),
        )

    def info(self, *files: Path) -> list[OrcaSlicerModelInfomation]:
        results: list[OrcaSlicerModelInfomation] = []
        for file in files:
            with native_errors(ModelReadError):
                native = orca.info(str(file.resolve()))
            info = NativeModelInfo.model_validate(native, from_attributes=True)
            results.append(
                OrcaSlicerModelInfomation(
                    filename=file.name,
                    file_path=file.resolve(),
                    size_x=info.max_x - info.min_x,
                    size_y=info.max_y - info.min_y,
                    size_z=info.max_z - info.min_z,
                    **info.model_dump(),
                )
            )
        return results

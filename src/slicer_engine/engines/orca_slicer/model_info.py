from pathlib import Path
from typing import Annotated

from pydantic import Field, FilePath, validate_call

from slicer_engine.core.exceptions.common import ModelReadError
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)
from slicer_engine.schemas.engines.model_preview import ModelPreviewObject
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerModelInfomation,
    OrcaSlicerPlateModelInformation,
    OrcaSlicerSlicerSettingsType,
)

from . import orca
from .plate import (
    OrcaPlateEmptyError,
    OrcaPlateNotFoundError,
    OrcaPlateReferenceError,
    validate_orca_plate,
)

__all__ = [
    "OrcaPlateEmptyError",
    "OrcaPlateNotFoundError",
    "OrcaPlateReferenceError",
    "OrcaSlicerModelInfo",
]


class OrcaSlicerModelInfo(
    BaseModelInfo[OrcaSlicerSlicerSettingsType, OrcaSlicerModelInfomation]
):
    @validate_call
    def list_preview_objects(
        self,
        file: FilePath,
        *,
        plate_id: Annotated[int, Field(ge=1, le=2147483647)] | None = None,
    ) -> list[ModelPreviewObject]:
        if plate_id is not None:
            validate_orca_plate(file, plate_id)
        with native_errors(ModelReadError):
            objects = orca.list_preview_objects(
                str(file.resolve()), plate_id or 0
            )
        return [
            ModelPreviewObject.model_validate(item, from_attributes=True)
            for item in objects
        ]

    @validate_call
    def info_plate(
        self,
        file: FilePath,
        *,
        plate_id: Annotated[int, Field(ge=1, le=2147483647)],
    ) -> OrcaSlicerPlateModelInformation:
        validate_orca_plate(file, plate_id)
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

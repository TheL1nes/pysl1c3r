from abc import ABC
from pathlib import Path
from typing import ClassVar, Generic, TypeVar

from slicer_engine.core import (
    COMMON_ALLOWED_MESH_FILES,
    BaseModelInfomation,
    BaseSlicerSettings,
    ModelToSmallError,
)
from slicer_engine.engines.base import BaseModelInfo, BaseModelValidator

__all__ = ["CommonModelValidator"]

ModelInformationType = TypeVar(
    "ModelInformationType", bound=BaseModelInfomation
)
SlicerSettingsType = TypeVar("SlicerSettingsType", bound=BaseSlicerSettings)


class CommonModelValidator(
    Generic[ModelInformationType, SlicerSettingsType],  # noqa: UP046
    BaseModelValidator[
        BaseModelInfo[SlicerSettingsType, ModelInformationType],
        SlicerSettingsType,
    ],
    ABC,
):
    allowed_mesh_files: ClassVar[tuple[str, ...]] = tuple(
        COMMON_ALLOWED_MESH_FILES
    )

    def validate(self, *files: Path) -> None:
        if not files:
            raise ValueError("At least one model is required")
        if not_allowed_files := [
            file
            for file in files
            if file.suffix.lower() not in self.allowed_mesh_files
        ]:
            raise ValueError(f"Not allowed model formats: {not_allowed_files}")
        if not_exists_files := [file for file in files if not file.is_file()]:
            raise FileNotFoundError(
                f"Model files do not exist: {not_exists_files}"
            )
        for model_info in self.model_info.info(*files):
            if model_info.volume < 0.1:
                raise ModelToSmallError(
                    None, f"Model {model_info.filename} to small", [], {}
                )

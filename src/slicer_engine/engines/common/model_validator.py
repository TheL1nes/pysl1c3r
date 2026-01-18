from abc import ABC
from pathlib import Path
from typing import Generic, TypeVar

from slicer_engine.core import (
    COMMON_ALLOWED_MESH_FILES,
    BaseModelInfomation,
    BaseSlicerSettings,
    ModelToSmallError,
)
from slicer_engine.engines.base import BaseModelInfo, BaseModelValidator

ModelInformationType = TypeVar(
    "ModelInformationType", bound="BaseModelInfomation"
)
SlicerSettingsType = TypeVar("SlicerSettingsType", bound="BaseSlicerSettings")


class CommonModelValidator(
    Generic[ModelInformationType, SlicerSettingsType],  # noqa: UP046
    BaseModelValidator[
        BaseModelInfo[SlicerSettingsType, ModelInformationType],
        BaseSlicerSettings,
    ],
    ABC,
):
    async def validate(self, *files: Path) -> None:
        if not files:
            raise ValueError("Not provide files")
        elif not_allowed_files := list(
            filter(
                lambda file: "." + file.name.split(".")[-1]
                not in COMMON_ALLOWED_MESH_FILES,
                files,
            )
        ):
            raise FileExistsError(f"Not allowed files: {not_allowed_files}")
        elif not_exists_files := list(
            filter(
                lambda file: not file.is_file(),
                files,
            )
        ):
            raise FileExistsError(f"Not exists files : {not_exists_files}")

        models_information = await self._model_info.info(*files)
        for model_info in models_information:
            if model_info.volume < 0.1:
                raise ModelToSmallError(
                    None, f"Model {model_info.filename} to small", [], {}
                )

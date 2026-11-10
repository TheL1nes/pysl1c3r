from pathlib import Path
from typing import Generic, TypeVar

from slicer_engine.core.exceptions.common import ModelReadError
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)
from slicer_engine.schemas.engines.prusa_slicer import PSModelInfomation
from slicer_engine.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)

from .. import prusa

__all__ = ["PSModelInfo"]


SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)


class PSModelInfo(
    Generic[SlicerSettingsType],  # noqa: UP046
    BaseModelInfo[SlicerSettingsType, PSModelInfomation],
):
    def info(self, *files: Path) -> list[PSModelInfomation]:
        results: list[PSModelInfomation] = []
        for file in files:
            with native_errors(ModelReadError):
                native = prusa.info(str(file.resolve()))
            info = NativeModelInfo.model_validate(native, from_attributes=True)
            results.append(
                PSModelInfomation(
                    filename=file.name,
                    file_path=file.resolve(),
                    size_x=info.max_x - info.min_x,
                    size_y=info.max_y - info.min_y,
                    size_z=info.max_z - info.min_z,
                    **info.model_dump(),
                )
            )
        return results

from pathlib import Path

from slicer_engine.core.exceptions.common import ModelReadError
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.schemas.engines.dragonfruit.models import (
    ModelInfo,
)
from slicer_engine.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
)
from slicer_engine.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)

from . import bindings

__all__ = ["DragonfruitModelInfo"]


class DragonfruitModelInfo(BaseModelInfo[DragonfruitSlicerSettings, ModelInfo]):
    def info(self, *files: Path) -> list[ModelInfo]:
        result: list[ModelInfo] = []
        for file in files:
            with native_errors(ModelReadError):
                native = bindings.info(file.resolve())
            info = NativeModelInfo.model_validate_json(native)
            result.append(
                ModelInfo(
                    filename=file.name,
                    file_path=file.resolve(),
                    **info.model_dump(),
                )
            )
        return result

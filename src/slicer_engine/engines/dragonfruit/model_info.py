from pathlib import Path

from slicer_engine.engines.base import BaseModelInfo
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
            info = NativeModelInfo.model_validate_json(
                bindings.info(file.resolve())
            )
            result.append(
                ModelInfo(
                    filename=file.name,
                    file_path=file.resolve(),
                    **info.model_dump(),
                )
            )
        return result

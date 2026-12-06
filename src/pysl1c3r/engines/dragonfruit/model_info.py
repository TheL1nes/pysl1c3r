from pathlib import Path

from pysl1c3r.core.exceptions.common import ModelReadError
from pysl1c3r.engines.base import BaseModelInfo
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.schemas.engines.dragonfruit.models import (
    ModelInfo,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
)
from pysl1c3r.schemas.engines.model_info import (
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

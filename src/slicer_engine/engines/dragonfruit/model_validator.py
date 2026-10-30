from pydantic import FilePath, validate_call

from slicer_engine.engines.base import BaseModelValidator
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
)

from .model_info import DragonfruitModelInfo

__all__ = ["DragonfruitModelValidator"]


class DragonfruitModelValidator(
    BaseModelValidator[DragonfruitModelInfo, DragonfruitSlicerSettings]
):
    @validate_call
    async def validate(
        self, *files: FilePath, require_on_plate: bool = False
    ) -> None:
        if len(files) != 1:
            raise ValueError("DragonFruit requires exactly one input file")
        (information,) = await self.model_info.info(*files)
        if require_on_plate and information.min_z != 0:
            raise ValueError(
                "DragonFruit slicing requires min_z=0 without an explicit job "
                "covering the model's Z range"
            )

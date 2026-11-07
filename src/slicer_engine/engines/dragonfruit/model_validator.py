from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    ModelInfo,
)

__all__ = ["DragonfruitModelValidator"]


class DragonfruitModelValidator(
    CommonModelValidator[ModelInfo, DragonfruitSlicerSettings]
):
    allowed_mesh_files = (".stl", ".bin")

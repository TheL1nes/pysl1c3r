from typing import ClassVar

from pysl1c3r.engines.common import CommonModelValidator
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    ModelInfo,
)

__all__ = ["DragonfruitModelValidator"]


class DragonfruitModelValidator(
    CommonModelValidator[ModelInfo, DragonfruitSlicerSettings]
):
    allowed_mesh_files: ClassVar[tuple[str, ...]] = (".stl", ".bin")

from typing import Literal

from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult

__all__ = ["ArchiveMetadata", "ArchiveThumbnail"]


class ArchiveMetadata(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    layers: int = Field(ge=0)
    seconds: float = Field(ge=0)
    milliliters: float = Field(ge=0)
    image_volume_ml: float | None = Field(ge=0)
    recalculated_material_ml: float | None = Field(ge=0)


class ArchiveThumbnail(BaseSlicerResult):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    data: bytes
    source: Literal["unknown"]
    processing: Literal["uvtools"]
    format: Literal["PNG"]

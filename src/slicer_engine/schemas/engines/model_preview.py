from typing import Annotated, Literal

from pydantic import Field

from slicer_engine.core import BaseSlicerResult
from slicer_engine.core.schema.mixin import BaseSlicerSchema

__all__ = ["ModelPreview", "ModelPreviewSettings"]

ColorChannel = Annotated[int, Field(ge=0, le=255)]


class ModelPreviewSettings(BaseSlicerSchema):
    params_priority_: int = 2
    width: int = Field(default=512, ge=32, le=4096)
    height: int = Field(default=512, ge=32, le=4096)
    view: Literal["isometric", "top"] = "isometric"
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    background: tuple[
        ColorChannel, ColorChannel, ColorChannel, ColorChannel
    ] = (
        255,
        255,
        255,
        255,
    )


class ModelPreview(BaseSlicerResult):
    source: Literal["generated"] = "generated"
    format: Literal["PNG"] = "PNG"
    width: int = Field(ge=32, le=4096)
    height: int = Field(ge=32, le=4096)
    view: Literal["isometric", "top"]
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    material_colors: Literal["not_rendered"] = "not_rendered"
    data: bytes

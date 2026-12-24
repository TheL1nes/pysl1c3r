from typing import Annotated, Literal

from pydantic import Field

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.core.schema.mixin import BaseSlicerSchema

__all__ = ["ModelPreview", "ModelPreviewSettings"]

ColorChannel = Annotated[int, Field(ge=0, le=255)]


class ModelPreviewSettings(BaseSlicerSchema):
    params_priority_: int = 2
    width: int = Field(default=512, ge=32, le=4096)
    height: int = Field(default=512, ge=32, le=4096)
    view: Literal["isometric", "top"] = "isometric"
    material_colors: bool = False
    model_color: tuple[ColorChannel, ColorChannel, ColorChannel] = (
        255,
        255,
        255,
    )
    background: tuple[
        ColorChannel, ColorChannel, ColorChannel, ColorChannel
    ] = (255, 255, 255, 255)


class ModelPreview(BaseSlicerResult):
    source: Literal["generated"] = "generated"
    format: Literal["PNG"] = "PNG"
    width: int = Field(ge=32, le=4096)
    height: int = Field(ge=32, le=4096)
    view: Literal["isometric", "top"]
    material_colors: Literal["not_rendered", "rendered"] = "not_rendered"
    data: bytes

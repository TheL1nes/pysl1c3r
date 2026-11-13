from typing import Annotated, Literal

from pydantic import Field, model_validator

from slicer_engine.core import BaseSlicerResult
from slicer_engine.core.schema.mixin import BaseSlicerSchema

__all__ = [
    "ModelPreview",
    "ModelPreviewObject",
    "ModelPreviewPart",
    "ModelPreviewSettings",
]

ColorChannel = Annotated[int, Field(ge=0, le=255)]


class ModelPreviewSettings(BaseSlicerSchema):
    params_priority_: int = 2
    width: int = Field(default=512, ge=32, le=4096)
    height: int = Field(default=512, ge=32, le=4096)
    view: Literal["isometric", "top"] = "isometric"
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    object_index: int | None = Field(default=None, ge=0, le=2147483647)
    instance_index: int | None = Field(default=None, ge=0, le=2147483647)
    background: tuple[
        ColorChannel, ColorChannel, ColorChannel, ColorChannel
    ] = (
        255,
        255,
        255,
        255,
    )

    @model_validator(mode="after")
    def validate_selection(self) -> "ModelPreviewSettings":
        if self.instance_index is not None and self.object_index is None:
            raise ValueError("Instance selection requires an object")
        return self


class ModelPreviewPart(BaseSlicerResult):
    part_index: int = Field(ge=0)
    name: str
    role: Literal[
        "model",
        "negative",
        "modifier",
        "support_blocker",
        "support_enforcer",
        "unknown",
    ]


class ModelPreviewObject(BaseSlicerResult):
    object_index: int = Field(ge=0)
    name: str
    instance_count: int = Field(ge=1)
    parts: list[ModelPreviewPart] = Field(default_factory=list)


class ModelPreview(BaseSlicerResult):
    source: Literal["generated"] = "generated"
    format: Literal["PNG"] = "PNG"
    width: int = Field(ge=32, le=4096)
    height: int = Field(ge=32, le=4096)
    view: Literal["isometric", "top"]
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    object_index: int | None = Field(default=None, ge=0, le=2147483647)
    instance_index: int | None = Field(default=None, ge=0, le=2147483647)
    material_colors: Literal["not_rendered"] = "not_rendered"
    data: bytes

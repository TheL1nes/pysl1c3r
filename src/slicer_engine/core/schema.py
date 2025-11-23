from pathlib import Path

from pydantic import BaseModel, Field

__all__ = [
    "BasePrusaSlicerOptions",
    "BasePrusaSlicerSchema",
    "BaseSliceSettings",
    "BaseSlicerResult",
    "BaseSlicerSettings",
]


class BasePrusaSlicerSchema(BaseModel):
    params_priority_: int = Field(ge=1, le=4)


class BasePrusaSlicerOptions(BasePrusaSlicerSchema):
    params_priority_: int = 2


class BaseSlicerSettings(BaseModel):
    slicer_path: Path


class BaseSliceSettings(BaseModel):
    pass


class BaseSlicerResult(BaseModel):
    pass

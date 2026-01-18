from pathlib import Path

from pydantic import BaseModel, model_validator

from .mixin import base_validate_model_before_init

__all__ = [
    "BaseSliceSettings",
    "BaseSlicerResult",
    "BaseSlicerSettings",
]


class BaseSlicerSettings(BaseModel):
    slicer_path: Path


class BaseSliceSettings(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return base_validate_model_before_init(data)


class BaseSlicerResult(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return base_validate_model_before_init(data)

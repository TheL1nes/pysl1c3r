from pydantic import BaseModel, Field, model_validator

from .mixin import base_validate_model_before_init

__all__ = [
    "BaseSliceSettings",
    "BaseSlicerResult",
    "BaseSlicerSettings",
]


class BaseSlicerSettings(BaseModel):
    threads: int = Field(default=2, ge=1)
    release_memory: bool = True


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

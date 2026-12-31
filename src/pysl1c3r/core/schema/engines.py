from pydantic import BaseModel, Field, model_validator

from .mixin import base_validate_model_before_init

__all__ = [
    "BaseSliceSettings",
    "BaseSlicerResult",
    "BaseSlicerSettings",
]


class BaseSlicerSettings(
    BaseModel, extra="forbid", validate_assignment=True, validate_default=True
):
    threads: int = Field(default=2, ge=1)
    release_memory: bool = True


class BaseSliceSettings(
    BaseModel, extra="forbid", validate_assignment=True, validate_default=True
):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return base_validate_model_before_init(data)


class BaseSlicerResult(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return base_validate_model_before_init(data)

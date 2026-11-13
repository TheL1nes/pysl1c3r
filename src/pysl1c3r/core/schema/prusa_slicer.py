from pydantic import Field

from .mixin import BaseSlicerSchema

__all__ = [
    "BasePrusaSlicerOptions",
    "BasePrusaSlicerSchema",
]


class BasePrusaSlicerSchema(BaseSlicerSchema):
    params_priority_: int = Field(ge=1, le=4)


class BasePrusaSlicerOptions(BasePrusaSlicerSchema):
    params_priority_: int = 2

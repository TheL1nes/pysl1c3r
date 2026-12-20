# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, ClassVar

from pydantic import ConfigDict, Field, model_validator

from pysl1c3r.core import BaseSlicerResult


class Estimate(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    material_g: float
    material_ml: float
    estimated_print_time: float
    model_material_g: float
    model_material_ml: float
    support_material_g: float
    support_material_ml: float

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


class Result(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    estimate: Estimate
    output_path: str
    settings_json: str
    calculation_time: float

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


class ModelInfo(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    volume: float
    number_of_facets: Annotated[int, Field(ge=0, le=18446744073709551615)]
    number_of_parts: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    manifold: bool

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


__all__ = ["Estimate", "ModelInfo", "Result"]

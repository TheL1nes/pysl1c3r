# Generated from native definitions. Regenerate instead of editing.
from pathlib import Path
from typing import Annotated, ClassVar

from pydantic import ConfigDict, Field, model_validator

from pysl1c3r.core import (
    BaseSlicerResult,
)


class Estimate(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    material_g: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    material_ml: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    model_material_g: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    model_material_ml: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_material_g: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_material_ml: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    estimated_print_time: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    layers: Annotated[int, Field(ge=0, le=4294967295)]
    support_count: Annotated[int, Field(ge=0, le=18446744073709551615)]
    support_strategy: str
    calculation_time: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    output_mesh: (Path) | None
    model_triangle_count: Annotated[int, Field(ge=0, le=18446744073709551615)]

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
    min_x: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    min_y: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    min_z: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    max_x: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    max_y: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    max_z: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    number_of_facets: Annotated[int, Field(ge=0, le=18446744073709551615)]
    volume: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    number_of_parts: Annotated[int, Field(ge=0, le=18446744073709551615)]
    manifold: bool

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


__all__ = ["Estimate", "ModelInfo"]

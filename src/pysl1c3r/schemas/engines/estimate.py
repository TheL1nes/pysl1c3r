from typing import ClassVar

from pydantic import ConfigDict, Field

from pysl1c3r.core import BaseSlicerResult

__all__ = ["PrintEstimate"]


class PrintEstimate(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(allow_inf_nan=False)

    material_g: float = Field(
        ge=0, description="Total material usage in grams."
    )
    material_ml: float | None = Field(
        default=None, ge=0, description="Total volume in ml (cm³), when known."
    )
    estimated_print_time: float = Field(
        ge=0,
        description="Slicer prediction in seconds.",
    )
    model_material_g: float = Field(
        ge=0, description="Model material in grams."
    )
    model_material_ml: float | None = Field(
        default=None, ge=0, description="Model volume in ml (cm³), when known."
    )
    support_material_g: float = Field(
        ge=0,
        description="Supports in grams, including the SLA pad when enabled.",
    )
    support_material_ml: float | None = Field(
        default=None,
        ge=0,
        description="Support volume in ml (cm³), including the SLA pad, when known.",
    )

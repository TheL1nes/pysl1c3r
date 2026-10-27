from datetime import timedelta

from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult

__all__ = ["PrintEstimate"]


class PrintEstimate(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    material_g: float | None = Field(ge=0)
    material_ml: float = Field(ge=0)
    estimated_print_time: timedelta | None = Field(ge=timedelta(0))
    model_material_g: float | None = Field(default=None, ge=0)
    model_material_ml: float | None = Field(default=None, ge=0)
    support_material_g: float | None = Field(default=None, ge=0)
    support_material_ml: float | None = Field(default=None, ge=0)

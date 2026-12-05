from typing import Generic, TypeVar

from pydantic import ConfigDict, Field, FilePath
from typing_extensions import TypeVar as TypeVarWithDefault

from slicer_engine.core import BaseSlicerResult
from slicer_engine.core.schema.mixin import BaseSlicerSchema

from .estimate import PrintEstimate

__all__ = ["SliceResult"]

SettingsType = TypeVar("SettingsType", bound=BaseSlicerSchema)
EstimateType = TypeVarWithDefault(
    "EstimateType", bound=PrintEstimate, default=PrintEstimate
)


class SliceResult(BaseSlicerResult, Generic[SettingsType, EstimateType]):
    model_config = ConfigDict(from_attributes=True, allow_inf_nan=False)

    estimate: EstimateType
    output_path: FilePath
    settings: SettingsType
    calculation_time: float = Field(
        ge=0, description="Calculation time in seconds."
    )

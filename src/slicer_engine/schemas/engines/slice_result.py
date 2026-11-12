from typing import Generic, TypeVar

from pydantic import ConfigDict, Field, FilePath

from slicer_engine.core import BaseSlicerResult
from slicer_engine.core.schema.mixin import BaseSlicerSchema

from .estimate import PrintEstimate

__all__ = ["SliceResult"]

SettingsType = TypeVar("SettingsType", bound=BaseSlicerSchema)


class SliceResult(BaseSlicerResult, Generic[SettingsType]):  # noqa: UP046
    model_config = ConfigDict(from_attributes=True, allow_inf_nan=False)

    estimate: PrintEstimate
    output_path: FilePath
    settings: SettingsType
    calculation_time: float = Field(
        ge=0, description="Calculation time in seconds."
    )

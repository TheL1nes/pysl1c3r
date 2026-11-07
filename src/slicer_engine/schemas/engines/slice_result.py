from datetime import timedelta
from typing import Generic, TypeVar

from pydantic import ConfigDict, Field, FilePath

from slicer_engine.core import BaseSlicerResult
from slicer_engine.core.schema.mixin import BaseSlicerSchema

from .estimate import PrintEstimate

__all__ = ["SliceResult"]

SettingsType = TypeVar("SettingsType", bound=BaseSlicerSchema)


class SliceResult(BaseSlicerResult, Generic[SettingsType]):  # noqa: UP046
    model_config = ConfigDict(from_attributes=True)

    estimate: PrintEstimate
    output_path: FilePath
    settings: SettingsType
    calculation_time: timedelta = Field(ge=timedelta(0))

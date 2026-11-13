from pydantic import Field

from slicer_engine.core import BaseSlicerResult
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["PrusaPlateEstimate", "PrusaPlateObject", "PrusaPlateSliceResult"]


class PrusaPlateObject(BaseSlicerResult):
    name: str
    instance_count: int = Field(ge=1)


class PrusaPlateEstimate(PrintEstimate):
    plate_id: int = Field(ge=1)


class PrusaPlateSliceResult(SliceResult[PrintOptions]):
    plate_id: int = Field(ge=1)

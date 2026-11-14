from pydantic import Field

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.schemas.engines.prusa_slicer.estimate import PrusaEstimateResult
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = ["PrusaPlateEstimate", "PrusaPlateObject", "PrusaPlateSliceResult"]


class PrusaPlateObject(BaseSlicerResult):
    name: str
    instance_count: int = Field(ge=1)


class PrusaPlateEstimate(PrusaEstimateResult):
    plate_id: int = Field(ge=1)


class PrusaPlateSliceResult(SliceResult[PrintOptions]):
    plate_id: int = Field(ge=1)

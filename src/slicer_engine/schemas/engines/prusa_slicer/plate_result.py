from pydantic import Field

from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["PrusaPlateEstimate", "PrusaPlateSliceResult"]


class PrusaPlateEstimate(PrintEstimate):
    plate_id: int = Field(ge=1)


class PrusaPlateSliceResult(SliceResult[PrintOptions]):
    plate_id: int = Field(ge=1)

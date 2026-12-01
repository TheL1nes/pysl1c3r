from pydantic import Field

from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["PrusaPrintEstimate", "PrusaSliceResult"]


class PrusaPrintEstimate(PrintEstimate):
    plate_id: int | None = Field(default=None, ge=1)


class PrusaSliceResult(SliceResult[PrintOptions]):
    plate_id: int | None = Field(default=None, ge=1)

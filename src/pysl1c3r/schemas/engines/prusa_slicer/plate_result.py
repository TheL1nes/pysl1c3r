from pydantic import Field

from pysl1c3r.schemas.engines.estimate import PrintEstimate
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = ["PrusaPrintEstimate", "PrusaSliceResult"]


class PrusaPrintEstimate(PrintEstimate):
    plate_id: int | None = Field(default=None, ge=1)


class PrusaSliceResult(SliceResult[PrintOptions]):
    plate_id: int | None = Field(default=None, ge=1)

from pydantic import Field

from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["OrcaPlateEstimate", "OrcaPlateSliceResult"]


class OrcaPlateEstimate(PrintEstimate):
    plate_id: int = Field(ge=1)


class OrcaPlateSliceResult(SliceResult[PrintOptions]):
    plate_id: int = Field(ge=1)

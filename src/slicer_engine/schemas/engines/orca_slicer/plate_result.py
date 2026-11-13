from pydantic import Field

from slicer_engine.schemas.engines.orca_slicer.estimate import (
    OrcaPrintEstimate,
    OrcaSliceResult,
)

__all__ = ["OrcaPlateEstimate", "OrcaPlateSliceResult"]


class OrcaPlateEstimate(OrcaPrintEstimate):
    plate_id: int = Field(ge=1)


class OrcaPlateSliceResult(OrcaSliceResult):
    plate_id: int = Field(ge=1)

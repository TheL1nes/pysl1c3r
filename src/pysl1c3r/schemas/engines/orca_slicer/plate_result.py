from pydantic import Field

from pysl1c3r.schemas.engines.orca_slicer.estimate import (
    OrcaPrintEstimate,
    OrcaSliceResult,
)

__all__ = ["OrcaPlateEstimate", "OrcaPlateSliceResult"]


class OrcaPlateEstimate(OrcaPrintEstimate):
    plate_id: int = Field(ge=1)


class OrcaPlateSliceResult(OrcaSliceResult):
    plate_id: int = Field(ge=1)

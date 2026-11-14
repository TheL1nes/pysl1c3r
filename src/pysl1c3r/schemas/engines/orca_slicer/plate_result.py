from pydantic import Field

from pysl1c3r.schemas.engines.orca_slicer.estimate import (
    OrcaEstimateResult,
    OrcaSliceResult,
)

__all__ = ["OrcaPlateEstimate", "OrcaPlateSliceResult"]


class OrcaPlateEstimate(OrcaEstimateResult):
    plate_id: int = Field(ge=1)


class OrcaPlateSliceResult(OrcaSliceResult):
    plate_id: int = Field(ge=1)

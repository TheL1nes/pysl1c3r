from slicer_engine.engines.base import BaseSlicer
from slicer_engine.schemas import (
    PSFDMSliceResult,
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
)

__all__ = ["PSFDMSlicer"]


class PSFDMSlicer(
    BaseSlicer[PSFDMSlicerSettings, PSFDMSliceSettings, PSFDMSliceResult]
):
    async def slice(self, *, settings: PSFDMSliceSettings) -> PSFDMSliceResult:
        raise NotImplementedError

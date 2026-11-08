from datetime import timedelta

from pydantic import BaseModel, FilePath

from slicer_engine.core import (
    BaseSlicerResult,
    PrusaSlicerSLAStatusEnum,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate

from .input import PrintOptions

__all__ = ["PSSLASliceResult", "PSSLASliceResultSettings"]


class PSSLASliceResultSettings(BaseModel):
    settings: PrintOptions
    estimate: PrintEstimate


class PSSLASliceResult(BaseSlicerResult):
    archive_path: FilePath
    slicer_run_steps: list[PrusaSlicerSLAStatusEnum]
    slicer_run_warnings: dict[PrusaSlicerSLAStatusEnum, str]
    slice_time: timedelta

    slice_settings: PSSLASliceResultSettings

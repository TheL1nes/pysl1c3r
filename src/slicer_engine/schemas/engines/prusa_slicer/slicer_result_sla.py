from datetime import timedelta

from uvtools.schemas.uvtools_results.print_properties_result import (
    UVToolsPrintAllPropertiesResult,
)

from slicer_engine.core import (
    BaseSlicerResult,
    PrusaSlicerSLAStatusEnum,
)

__all__ = ["PSSLASliceResult", "PSSLASliceResultSettings"]


class PSSLASliceResultSettings(UVToolsPrintAllPropertiesResult): ...


class PSSLASliceResult(BaseSlicerResult):
    slicer_run_steps: list[PrusaSlicerSLAStatusEnum]
    slicer_run_warnings: dict[PrusaSlicerSLAStatusEnum, str]
    slice_time: timedelta

    slice_settings: PSSLASliceResultSettings

from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from slicer_engine.core import PATH_TO_PRUSA_SLICER_SLA_DATADIR
from slicer_engine.core.exceptions.common import NativeSlicerError
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.configuration import native_transforms
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

from .. import prusa
from ..common import PSCommonSlicer
from .model_validator import PSSLAModelValidator

__all__ = ["PSSLASlicer"]


class PSSLASlicer(
    PSCommonSlicer[PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator]
):
    profile_directories = (
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "printer",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_print",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_material",
    )

    def __init__(
        self,
        *,
        slicer_settings: PSSLASlicerSettings | None = None,
        model_validator: PSSLAModelValidator,
    ):
        super().__init__(
            slicer_settings=slicer_settings or PSSLASlicerSettings(),
            model_validator=model_validator,
        )

    def estimate(
        self,
        *files: Path,
        settings: PSSLASliceSettings | None = None,
    ) -> PrintEstimate:
        files, settings = self._before_slice(*files, settings=settings)
        profiles, options = self.configuration(settings)
        transforms = (
            settings.transform_options if settings else None
        ) or self.slicer_settings.transform_options
        transforms_json = native_transforms(transforms)
        with native_errors(NativeSlicerError):
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                "sla",
                "",
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
            )
        return PrintEstimate.model_validate(
            result.estimate, from_attributes=True
        )

    def _slice(
        self,
        *files: Path,
        settings: PSSLASliceSettings | None = None,
    ) -> SliceResult[PrintOptions]:
        profiles, options = self.configuration(settings)
        directory = settings.output if settings else Path(gettempdir())
        output = (directory / f"{uuid4().hex}").resolve()
        transforms = (
            settings.transform_options if settings else None
        ) or self.slicer_settings.transform_options
        transforms_json = native_transforms(transforms)
        with native_errors(NativeSlicerError):
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                "sla",
                str(output),
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
            )
        return SliceResult[PrintOptions](
            estimate=PrintEstimate.model_validate(
                result.estimate, from_attributes=True
            ),
            output_path=Path(result.output_path),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=timedelta(seconds=result.calculation_time),
        )

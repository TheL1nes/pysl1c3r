from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from slicer_engine.core.exceptions.common import NativeSlicerError
from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.configuration import (
    native_transforms,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

from . import orca
from .model_validator import OrcaSlicerModelValidator
from .slice_files import generate_orca_slicer_slice_files

__all__ = ["OrcaSlicerSlicer"]


class OrcaSlicerSlicer(
    BaseSlicer[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        SliceResult[PrintOptions],
        OrcaSlicerModelValidator,
    ]
):
    def resolve_settings(
        self, settings: OrcaSlicerSliceSettingsType | None
    ) -> OrcaSlicerSlicerSettingsType:
        return (
            self.slicer_settings.model_copy(
                update={
                    name: getattr(settings, name)
                    for name in settings.model_fields_set
                }
            )
            if settings
            else self.slicer_settings
        )

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> PrintEstimate:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    effective.options.model_dump_json(
                        exclude_unset=True,
                        exclude=set(BaseSlicerSchema.model_fields),
                    )
                    if effective.options
                    else "{}",
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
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
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> SliceResult[PrintOptions]:
        effective = self.resolve_settings(settings)
        directory = effective.outputdir or Path(gettempdir())
        output = (directory / f"{uuid4().hex}.gcode").resolve()
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    effective.options.model_dump_json(
                        exclude_unset=True,
                        exclude=set(BaseSlicerSchema.model_fields),
                    )
                    if effective.options
                    else "{}",
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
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

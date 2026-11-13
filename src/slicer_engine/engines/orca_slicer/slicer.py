import json
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from slicer_engine.core.exceptions.common import NativeSlicerError
from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.configuration import (
    merge_settings,
    native_transforms,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.orca_slicer.plate_result import (
    OrcaPlateEstimate,
    OrcaPlateSliceResult,
)
from slicer_engine.schemas.engines.slice_result import SliceResult

from . import orca
from .model_validator import OrcaSlicerModelValidator
from .plate import validate_orca_plate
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
        if (
            settings is not None
            and settings.profile != self.slicer_settings.profile
        ):
            raise ValueError(
                "Slice settings must use the instance's Orca profile family"
            )
        return merge_settings(self.slicer_settings, settings)

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> PrintEstimate:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        if effective.plate_id is not None:
            if len(files) != 1:
                raise ValueError("Plate selection requires one 3MF project")
            validate_orca_plate(files[0], effective.plate_id)
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(settings),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
                    "",
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    effective.plate_id or 0,
                )
        if effective.plate_id is not None:
            estimate = PrintEstimate.model_validate(
                result.estimate, from_attributes=True
            )
            return OrcaPlateEstimate(
                **estimate.model_dump(), plate_id=effective.plate_id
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
        if effective.plate_id is not None:
            if len(files) != 1:
                raise ValueError("Plate selection requires one 3MF project")
            validate_orca_plate(files[0], effective.plate_id)
        directory = effective.outputdir or Path(gettempdir())
        output = (directory / f"{uuid4().hex}.gcode").resolve()
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(settings),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
                    str(output),
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    effective.plate_id or 0,
                )
        result_data = SliceResult[PrintOptions](
            estimate=PrintEstimate.model_validate(
                result.estimate, from_attributes=True
            ),
            output_path=Path(result.output_path),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )
        if effective.plate_id is not None:
            return OrcaPlateSliceResult(
                **result_data.model_dump(), plate_id=effective.plate_id
            )
        return result_data

    def options_configuration(
        self, settings: OrcaSlicerSliceSettingsType | None
    ) -> str:
        excluded = set(BaseSlicerSchema.model_fields)
        if settings is not None:
            for group in (settings.process_options, settings.filament_options):
                if group is not None:
                    excluded.update(group.to_dict())
        options = (
            self.slicer_settings.options.model_dump(
                mode="json", exclude_unset=True, exclude=excluded
            )
            if self.slicer_settings.options is not None
            else {}
        )
        if settings is not None and settings.options is not None:
            options.update(
                settings.options.model_dump(
                    mode="json",
                    exclude_unset=True,
                    exclude=set(BaseSlicerSchema.model_fields),
                )
            )
        return json.dumps(options)

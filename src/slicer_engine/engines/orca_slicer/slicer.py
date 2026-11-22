import json
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from slicer_engine.core import PrintTechnology
from slicer_engine.core.exceptions.common import NativeSlicerError
from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.configuration import (
    merge_settings,
    native_transforms,
)
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationCheck,
    ConfigurationValidation,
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
    def validate_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        profile_checked = False
        profile_errors: list[str] = []
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                if (
                    all(profiles)
                    and effective.printer
                    and effective.process
                    and effective.filaments
                ):
                    compatibility = orca.check_profile_compatibility(
                        self.options_configuration(settings),
                        [str(file.resolve()) for file in profiles if file],
                        effective.printer,
                        effective.process,
                        list(effective.filaments),
                    )
                    profile_checked = compatibility.checked
                    profile_errors = compatibility.errors
                result = orca.validate_configuration(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(settings),
                    [str(file.resolve()) for file in profiles if file],
                    native_transforms(effective.transform_options),
                    PrintTechnology.FDM,
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                )
        return ConfigurationValidation(
            fits=result.fits,
            model_checked=result.model_checked,
            print_checked=result.print_checked,
            errors=[*profile_errors, *filter(None, [result.error])],
            skipped=list(
                check
                for check in (
                    ConfigurationCheck.GEOMETRY,
                    None
                    if result.model_checked
                    else ConfigurationCheck.BUILD_VOLUME,
                    None
                    if result.print_checked
                    else ConfigurationCheck.PRINT_CONFIGURATION,
                    None
                    if profile_checked
                    else ConfigurationCheck.PROFILE_COMPATIBILITY,
                    ConfigurationCheck.SUPPORTS,
                    ConfigurationCheck.VENDOR_METADATA,
                )
                if check is not None
            ),
        )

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
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(settings),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    PrintTechnology.FDM,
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
                    self.options_configuration(settings),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    PrintTechnology.FDM,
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
            calculation_time=result.calculation_time,
        )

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

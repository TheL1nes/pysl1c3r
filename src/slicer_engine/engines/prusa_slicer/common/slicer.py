import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, Generic, TypeVar

from pydantic import BaseModel, JsonValue

from slicer_engine.core import PrintTechnology
from slicer_engine.core.exceptions.common import NativeSlicerError
from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.engines.base import BaseSlicer, IModelValidator
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.configuration import (
    merge_settings,
    native_transforms,
)
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationCheck,
    ConfigurationValidation,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.options import TransformOptions
from slicer_engine.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)
from slicer_engine.schemas.engines.slice_result import SliceResult

from .. import prusa

__all__ = ["PSCommonSlicer"]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)
ModelValidatorType = TypeVar("ModelValidatorType", bound=IModelValidator)
SliceSettingsType = TypeVar("SliceSettingsType", bound=PSSliceSettings)


class PSCommonSlicer(
    BaseSlicer[
        SlicerSettingsType,
        SliceSettingsType,
        SliceResult[PrintOptions],
        ModelValidatorType,
    ],
    Generic[SlicerSettingsType, SliceSettingsType, ModelValidatorType],  # noqa: UP046
    ABC,
):
    profile_directories: ClassVar[tuple[Path, Path, Path]]

    @abstractmethod
    def validate_configuration(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation: ...

    def check_configuration(
        self,
        *files: Path,
        settings: SliceSettingsType | None,
        technology: PrintTechnology,
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        profiles, options = self.configuration(settings)
        profile_paths = [
            next(
                (
                    str(path.resolve())
                    for path in profiles
                    if path.parent == directory
                ),
                "",
            )
            for directory in self.profile_directories
        ]
        with native_errors(NativeSlicerError):
            compatibility = prusa.check_profile_compatibility(
                options,
                profile_paths[0],
                profile_paths[1],
                profile_paths[2],
                technology,
            )
            result = prusa.validate_configuration(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                self.transform_configuration(settings),
                technology,
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
            )
        return ConfigurationValidation(
            fits=result.fits,
            model_checked=result.model_checked,
            print_checked=result.print_checked,
            errors=[*compatibility.errors, *filter(None, [result.error])],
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
                    if compatibility.checked
                    else ConfigurationCheck.PROFILE_COMPATIBILITY,
                    ConfigurationCheck.SUPPORTS,
                    ConfigurationCheck.VENDOR_METADATA,
                )
                if check is not None
            ),
        )

    def configuration(
        self, settings: SliceSettingsType | None
    ) -> tuple[list[Path], str]:
        profiles: list[Path] = []
        for field, directory in zip(
            ("printer_profile", "print_profile", "material_profile"),
            self.profile_directories,
            strict=True,
        ):
            name = getattr(settings, field, None) if settings else None
            if name is None:
                name = getattr(self.slicer_settings, field)
            if name is not None:
                profile = directory / f"{name}.ini"
                if not profile.is_file():
                    raise FileNotFoundError(profile)
                profiles.append(profile)
        options: dict[str, JsonValue] = {}
        for layer in (self.slicer_settings, settings):
            if layer is None:
                continue
            for field in type(layer).model_fields:
                value = getattr(layer, field)
                if field not in ("transform_options", "options") and isinstance(
                    value, BaseModel
                ):
                    options.update(
                        value.model_dump(
                            mode="json",
                            exclude_unset=True,
                            exclude_none=True,
                            exclude=set(BaseSlicerSchema.model_fields),
                        )
                    )
            if layer.options is not None:
                options.update(
                    layer.options.model_dump(
                        mode="json",
                        exclude_unset=True,
                        exclude_none=True,
                        exclude=set(BaseSlicerSchema.model_fields),
                    )
                )
        return profiles, json.dumps(options)

    def transform_configuration(
        self, settings: SliceSettingsType | None
    ) -> str:
        return native_transforms(
            merge_settings(
                self.slicer_settings.transform_options or TransformOptions(),
                settings.transform_options if settings is not None else None,
            )
        )

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar, Generic, Literal, TypeVar

from pydantic import BaseModel, JsonValue

from pysl1c3r.core import BuildPlateExceededError
from pysl1c3r.core.schema.mixin import BaseSlicerSchema
from pysl1c3r.engines.base import BaseSlicer, IModelValidator
from pysl1c3r.engines.configuration import (
    merge_settings,
    native_transforms,
)
from pysl1c3r.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationError,
    ConfigurationSkippedCheck,
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.prusa_slicer.estimate import PrusaEstimateResult
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.prusa_slicer.options import TransformOptions
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import (
    PrusaPlateObject,
)
from pysl1c3r.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)
from pysl1c3r.schemas.engines.slice_result import SliceResult

from .. import prusa
from .errors import prusa_errors

__all__ = ["PSCommonSlicer"]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)
ModelValidatorType = TypeVar("ModelValidatorType", bound=IModelValidator)
SliceSettingsType = TypeVar("SliceSettingsType", bound=PSSliceSettings)
PROJECT_EXTENSION = ".3mf"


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
    def estimate(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> PrusaEstimateResult: ...

    @abstractmethod
    def validate_build_volume(
        self, file: Path, *, settings: SliceSettingsType | None = None
    ) -> BuildVolumeValidation: ...

    @abstractmethod
    def validate_configuration(
        self, *, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation: ...

    @abstractmethod
    def validate_model_configuration(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation: ...

    @abstractmethod
    def plate_objects(
        self,
        file: Path,
        *,
        plate_id: int,
        settings: SliceSettingsType | None = None,
    ) -> list[PrusaPlateObject]: ...

    def inspect_plate_objects(
        self,
        file: Path,
        *,
        plate_id: int,
        settings: SliceSettingsType | None,
        technology: Literal["fdm", "sla"],
    ) -> list[PrusaPlateObject]:
        if file.suffix.lower() != PROJECT_EXTENSION:
            raise ValueError("Plate selection requires a 3MF project")
        profiles, options = self.configuration(settings)
        with prusa_errors():
            objects = prusa.prusa_plate_objects(
                str(file.resolve()),
                options,
                [str(profile.resolve()) for profile in profiles],
                technology,
                plate_id,
            )
        return [
            PrusaPlateObject(name=name, instance_count=count)
            for name, count in objects
        ]

    def check_model_configuration(
        self,
        *files: Path,
        settings: SliceSettingsType | None,
        technology: Literal["fdm", "sla"],
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        report = self.validate_configuration(settings=settings)
        if not report.valid:
            return report
        profiles, options = self.configuration(settings)
        errors = list(report.errors)
        try:
            with prusa_errors():
                result = prusa.run(
                    [str(file.resolve()) for file in files],
                    options,
                    [str(profile.resolve()) for profile in profiles],
                    self.transform_configuration(settings),
                    technology,
                    "",
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    self.selected_plate(settings),
                    0,
                    True,
                )
        except BuildPlateExceededError as error:
            errors.append(
                ConfigurationError(
                    setting="build_volume", message=error.detail or str(error)
                )
            )
            return ConfigurationValidation(
                valid=False, errors=errors, skipped=report.skipped
            )
        if result.validation_error:
            errors.append(ConfigurationError(message=result.validation_error))
        if not result.model_checked:
            return ConfigurationValidation(
                valid=not errors, errors=errors, skipped=report.skipped
            )
        skipped: tuple[ConfigurationSkippedCheck, ...] = (
            *(check for check in report.skipped if check != "model"),
            "geometry",
        )
        return ConfigurationValidation(
            valid=not errors, errors=errors, skipped=skipped
        )

    def check_configuration(
        self,
        *,
        settings: SliceSettingsType | None,
        technology: Literal["fdm", "sla"],
    ) -> ConfigurationValidation:
        profiles, options = self.configuration(settings)
        profile_paths = [
            next(
                (
                    str(profile.resolve())
                    for profile in profiles
                    if profile.parent == directory
                ),
                "",
            )
            for directory in self.profile_directories
        ]
        printer_path, print_path, material_path = profile_paths
        with prusa_errors():
            error = prusa.validate_prusa_configuration(
                options,
                [str(profile.resolve()) for profile in profiles],
                technology,
            )
            compatibility = prusa.check_prusa_profile_compatibility(
                options, printer_path, print_path, material_path, technology
            )
        errors = [ConfigurationError(message=error)] if error else []
        errors.extend(
            ConfigurationError(setting=setting, message=message)
            for setting, message in compatibility.errors
        )
        if compatibility.checked:
            return ConfigurationValidation(
                valid=not errors,
                errors=errors,
                skipped=("model", "profile_vendor"),
            )
        return ConfigurationValidation(
            valid=not errors,
            errors=errors,
            skipped=("model", "profile_compatibility", "profile_vendor"),
        )

    def check_build_volume(
        self,
        file: Path,
        *,
        settings: SliceSettingsType | None,
        technology: Literal["fdm", "sla"],
    ) -> BuildVolumeValidation:
        self._model_validator.validate(file)
        plate_id = self.selected_plate(settings)
        if plate_id and file.suffix.lower() != ".3mf":
            raise ValueError("Plate selection requires a 3MF project")
        transforms = self.transform_configuration(settings)
        transform_values = TransformOptions.model_validate_json(transforms)
        if transform_values.merge and not transform_values.dont_arrange:
            raise ValueError(
                "Build volume validation does not support arrangement"
            )
        profiles, options = self.configuration(settings)
        with prusa_errors():
            fits = prusa.fits_prusa_build_volume(
                str(file.resolve()),
                options,
                [str(p.resolve()) for p in profiles],
                technology,
                transforms,
                plate_id,
            )
        return BuildVolumeValidation(fits=fits)

    def selected_plate(self, settings: SliceSettingsType | None) -> int:
        if settings is not None and settings.plate_id is not None:
            return settings.plate_id
        return self.slicer_settings.plate_id or 0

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

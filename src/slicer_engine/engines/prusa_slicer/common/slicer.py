import json
from abc import ABC
from pathlib import Path
from typing import ClassVar, Generic, TypeVar

from pydantic import BaseModel, JsonValue

from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.engines.base import BaseSlicer, IModelValidator
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)
from slicer_engine.schemas.engines.slice_result import SliceResult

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

    def configuration(
        self, settings: SliceSettingsType | None
    ) -> tuple[list[Path], str]:
        profiles: list[Path] = []
        for field, directory in zip(
            ("printer_profile", "print_profile", "material_profile"),
            self.profile_directories,
            strict=True,
        ):
            name = (
                getattr(settings, field, None) if settings else None
            ) or getattr(self.slicer_settings, field)
            if name:
                profile = directory / f"{name}.ini"
                if not profile.is_file():
                    raise FileNotFoundError(profile)
                profiles.append(profile)
        options: dict[str, JsonValue] = {}
        fields: dict[str, None] = dict.fromkeys(
            [
                *type(self.slicer_settings).model_fields,
                *(type(settings).model_fields if settings else []),
            ]
        )
        for field in fields:
            value = (
                getattr(settings, field, None) if settings else None
            ) or getattr(self.slicer_settings, field, None)
            if field not in ("transform_options", "options") and isinstance(
                value, BaseModel
            ):
                options.update(
                    value.model_dump(
                        mode="json",
                        exclude_unset=True,
                        exclude=set(BaseSlicerSchema.model_fields),
                    )
                )
        explicit = (
            settings.options if settings else None
        ) or self.slicer_settings.options
        if explicit is not None:
            options.update(
                explicit.model_dump(
                    mode="json",
                    exclude_unset=True,
                    exclude_none=True,
                    exclude=set(BaseSlicerSchema.model_fields),
                )
            )
        return profiles, json.dumps(options)

import json
from abc import ABC, abstractmethod
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, JsonValue

from pysl1c3r.core import PrintTechnology
from pysl1c3r.core.catalog import PRUSA, bundle, preset
from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.core.exceptions.common import NativeSlicerError
from pysl1c3r.core.exceptions.prusa_slicer import (
    PlateOperationUnsupportedError,
)
from pysl1c3r.core.schema.mixin import BaseSlicerSchema
from pysl1c3r.engines.base import BaseSlicer, IModelValidator
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.engines.configuration import (
    merge_settings,
    native_transforms,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.prusa_slicer.options import TransformOptions
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import (
    PrusaPrintEstimate,
    PrusaSliceResult,
)
from pysl1c3r.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)

from .. import prusa

__all__ = ["PSCommonSlicer"]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)
ModelValidatorType = TypeVar("ModelValidatorType", bound=IModelValidator)
SliceSettingsType = TypeVar("SliceSettingsType", bound=PSSliceSettings)


@cache
def catalog_directory() -> TemporaryDirectory[str]:
    return TemporaryDirectory(prefix="prusa-profiles-")


def default_profile(vendor: str, printer: str, kind: str) -> str:
    machine = preset("prusa", vendor, "printer", printer)
    default = machine.get(f"default_{kind}_profile")
    if not isinstance(default, str) or not default:
        raise ValueError(f"Provide a {kind} profile for {printer}")
    return default.split(";")[0].strip('"')


@cache
def catalog_file(vendor: str, kind: str, name: str) -> Path:
    values = preset("prusa", vendor, kind, name)
    folder = Path(catalog_directory().name) / kind
    folder.mkdir(exist_ok=True)
    profile = folder / f"{uuid4().hex}.ini"
    profile.write_text(
        "".join(f"{key} = {value}\n" for key, value in values.items()),
        encoding="utf-8",
    )
    return profile


class PSCommonSlicer(
    BaseSlicer[
        SlicerSettingsType,
        SliceSettingsType,
        PrusaSliceResult,
        ModelValidatorType,
    ],
    Generic[SlicerSettingsType, SliceSettingsType, ModelValidatorType],  # noqa: UP046
    ABC,
):
    profile_directories: ClassVar[tuple[Path, Path, Path]]

    @abstractmethod
    def estimate(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> PrusaPrintEstimate: ...

    def selected_plate(
        self, files: tuple[Path, ...], settings: SliceSettingsType | None
    ) -> int:
        plate_id = (
            settings.plate_id
            if settings is not None and settings.plate_id is not None
            else self.slicer_settings.plate_id
        )
        if plate_id is None:
            return 0
        if len(files) != 1 or files[0].suffix.lower() != THREE_MF_EXTENSION:
            raise PlateOperationUnsupportedError(
                "Plate selection requires one 3MF project"
            )
        transforms = merge_settings(
            self.slicer_settings.transform_options or TransformOptions(),
            settings.transform_options if settings is not None else None,
        )
        if transforms.merge and not transforms.dont_arrange:
            raise PlateOperationUnsupportedError(
                "Arranging a selected plate is unsupported"
            )
        return plate_id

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
        plate_id = self.selected_plate(files, settings)
        profiles, options = self.configuration(settings)
        priorities = self.priority_profiles(profiles, settings)
        profile_paths = [
            next(
                (
                    str(path.resolve())
                    for path in profiles
                    if path.parent.name == directory.name
                ),
                "",
            )
            for directory in self.profile_directories
        ]
        profile_checked = False
        profile_errors: list[str] = []
        with native_errors(NativeSlicerError):
            if not any(
                file.suffix.lower() == THREE_MF_EXTENSION for file in files
            ):
                compatibility = prusa.check_profile_compatibility(
                    options,
                    profile_paths[0],
                    profile_paths[1],
                    profile_paths[2],
                    technology,
                )
                profile_checked = compatibility.checked
                profile_errors = compatibility.errors
            result = prusa.validate_configuration(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                self.transform_configuration(settings),
                technology,
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
                plate_id,
                priorities,
            )
        return ConfigurationValidation.from_native(
            result, profile_checked, profile_errors
        )

    def priority_profiles(
        self, profiles: list[Path], settings: SliceSettingsType | None
    ) -> list[int]:
        result = []
        for field, directory in zip(
            ("printer_profile", "print_profile", "material_profile"),
            self.profile_directories,
            strict=True,
        ):
            if any(
                layer is not None
                and field in layer.model_fields_set
                and getattr(layer, field) is not None
                for layer in (self.slicer_settings, settings)
            ):
                result.extend(
                    i
                    for i, profile in enumerate(profiles)
                    if profile.parent.name == directory.name
                )
        return result

    def configuration(
        self, settings: SliceSettingsType | None
    ) -> tuple[list[Path], str]:
        profiles = self.profile_files(settings)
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

    def printer_vendor(self, printer: str) -> str | None:
        machines, processes, _ = self.profile_directories
        if (machines / f"{printer}.ini").is_file():
            return None
        kind = "sla_printer" if processes.name == "sla_print" else "printer"
        return PRUSA[kind].get(printer)

    def compatible_profiles(
        self, printer: str, *, materials: bool
    ) -> list[str]:
        machines, processes, filaments = self.profile_directories
        directory = filaments if materials else processes
        technology = "sla" if processes.name == "sla_print" else "fdm"
        vendor = self.printer_vendor(printer)
        machine = (
            catalog_file(vendor, "printer", printer)
            if vendor
            else machines / f"{printer}.ini"
        )
        kind = directory.name
        names = (
            [
                key.removeprefix(f"{kind}:")
                for key in bundle("prusa", vendor)
                if key.startswith(f"{kind}:")
                and not key.startswith(f"{kind}:*")
            ]
            if vendor
            else [path.stem for path in directory.glob("*.ini")]
        )
        matches: list[str] = []
        conditions: dict[str, bool] = {}
        with TemporaryDirectory() as temp:
            empty = Path(temp) / "empty.ini"
            empty.touch()
            for name in names:
                path = directory / f"{name}.ini"
                condition = name
                if vendor:
                    try:
                        data = preset("prusa", vendor, kind, name)
                    except ValueError:
                        # Some presets inherit from removed base profiles.
                        continue
                    allowed = data.get("compatible_printers")
                    if isinstance(allowed, str) and allowed:
                        if printer in [
                            item.strip('"') for item in allowed.split(";")
                        ]:
                            matches.append(name)
                        continue
                    condition = str(
                        data.get("compatible_printers_condition", "")
                    )
                if condition not in conditions:
                    if vendor:
                        # A printer search must not apply a material's layer-height constraint.
                        path = Path(temp) / "condition.ini"
                        path.write_text(
                            f"compatible_printers_condition = {condition}\n",
                            encoding="utf-8",
                        )
                    result = prusa.check_profile_compatibility(
                        "{}",
                        str(machine),
                        str(empty if materials else path),
                        str(path if materials else empty),
                        technology,
                    )
                    conditions[condition] = result.checked and not result.errors
                if conditions[condition]:
                    matches.append(name)
        return matches

    def profile_files(self, settings: SliceSettingsType | None) -> list[Path]:
        profiles: list[Path] = []
        printer = (
            settings and settings.printer_profile
        ) or self.slicer_settings.printer_profile
        vendor = self.printer_vendor(printer or "")

        for field, directory in zip(
            ("printer_profile", "print_profile", "material_profile"),
            self.profile_directories,
            strict=True,
        ):
            name = getattr(settings, field, None) if settings else None
            if name is None:
                name = getattr(self.slicer_settings, field)
                if (
                    vendor
                    and field != "printer_profile"
                    and field not in self.slicer_settings.model_fields_set
                ):
                    name = default_profile(
                        vendor, printer or "", directory.name
                    )
            if name is None:
                continue
            if vendor:
                profile = catalog_file(vendor, directory.name, name)
            else:
                profile = directory / f"{name}.ini"
                if not profile.is_file():
                    raise FileNotFoundError(profile)
            profiles.append(profile)
        return profiles

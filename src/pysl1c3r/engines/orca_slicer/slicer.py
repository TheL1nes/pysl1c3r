from __future__ import annotations

import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from typing import Literal, Self
from uuid import uuid4
from zipfile import ZipFile

from pydantic import TypeAdapter, ValidationError

from pysl1c3r.core import (
    ORCA_SLICER_SYSTEM_PATH,
    PrintTechnology,
    get_orca_slicer_system_files,
)
from pysl1c3r.core.catalog import ORCA, bundle
from pysl1c3r.core.consts.common import (
    GCODE_3MF_SUFFIX,
    STEP_SUFFIXES,
    STL_SUFFIX,
    THREE_MF_EXTENSION,
)
from pysl1c3r.core.exceptions.common import NativeSlicerError
from pysl1c3r.core.schema.mixin import BaseSlicerSchema
from pysl1c3r.core.utils.orca_slicer import orca_profile
from pysl1c3r.engines.base import BaseSlicer
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.engines.configuration import (
    merge_settings,
    native_transforms,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.model_info import ModelInfo
from pysl1c3r.schemas.engines.model_preview import (
    ModelPreview,
    ModelPreviewSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from pysl1c3r.schemas.engines.orca_slicer.estimate import (
    OrcaConfiguration,
    OrcaPrintEstimate,
    OrcaSliceResult,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.model_info import (
    OrcaPreparedMesh,
    TransformMatrix,
)
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPlate,
    Project3MFPlateReferenceStatus,
    Project3MFSource,
)
from pysl1c3r.utils import save_json_temporary
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf.estimate import read_saved_estimates

from . import orca
from .errors import orca_errors
from .model_validator import OrcaSlicerModelValidator
from .slice_files import generate_orca_slicer_slice_files

__all__ = ["OrcaMeshBuilder", "OrcaSlicerSlicer"]

MeshOperation = (
    tuple[Literal["auto_orient", "center"], None]
    | tuple[Literal["rotate_z"], float]
)


class OrcaMeshBuilder:
    def __init__(self, slicer: OrcaSlicerSlicer, file: Path):
        self.slicer = slicer
        self.file = file
        self.operations: list[MeshOperation] = []

    def auto_orient(self) -> Self:
        self.operations.append(("auto_orient", None))
        return self

    def rotate_z(self, angle: float) -> Self:
        if not math.isfinite(angle):
            raise ValueError("Rotation must be finite")
        self.operations.append(("rotate_z", angle))
        return self

    def center(self) -> Self:
        self.operations.append(("center", None))
        return self

    def save(self, output_file_path: Path) -> OrcaPreparedMesh:
        return self.slicer.save_prepared_mesh(
            self.file, output_file_path, self.operations
        )


def native_estimate(
    result: orca.Estimate, plate: Project3MFPlate | None
) -> OrcaPrintEstimate:
    estimate = OrcaPrintEstimate.model_validate(result, from_attributes=True)
    estimate.plate = plate
    for warning in estimate.warnings:
        warning.plate_id = plate.plate_id if plate else 1
    return estimate


def native_material_assignments(
    assignments: list[OrcaMaterialAssignment] | None,
) -> list[orca.MaterialAssignment]:
    return [
        orca.MaterialAssignment(
            item.object_index, item.part_index, item.filament_slot
        )
        for item in assignments or []
    ]


def project_plate(
    files: tuple[Path, ...], plate_id: int | None
) -> tuple[Project3MFPlate | None, list[list[int]]]:
    if plate_id is None:
        return None, []
    if len(files) != 1 or files[0].suffix.lower() != THREE_MF_EXTENSION:
        raise ValueError("Plate selection requires one 3MF project")
    project = inspect_3mf_structure(files[0])
    plates = project.plates or []
    if sorted(plate.plate_id for plate in plates) != list(
        range(1, len(plates) + 1)
    ):
        raise ValueError("Project plate IDs must be consecutive from 1")
    plate = next(
        (plate for plate in plates if plate.plate_id == plate_id), None
    )
    if plate is None:
        raise ValueError(f"Plate {plate_id} not found")
    indices = [instance.build_item_index for instance in plate.instances]
    if (
        not indices
        or len(set(indices)) != len(indices)
        or any(
            instance.status != Project3MFPlateReferenceStatus.RESOLVED
            for instance in plate.instances
        )
    ):
        raise ValueError(
            f"Plate {plate_id} has empty or ambiguous object references"
        )
    if any(
        instance.build_item_index in indices
        for other in plates
        if other is not plate
        for instance in other.instances
    ):
        raise ValueError("A build instance belongs to multiple plates")
    selected_ids = {instance.object_id for instance in plate.instances}
    grouped: dict[int, list[int]] = {}
    counts: dict[int, int] = {}
    for index, instance in enumerate(project.instances):
        if instance.object_id in selected_ids:
            grouped.setdefault(instance.object_id, [])
            instance_index = counts.get(instance.object_id, 0)
            counts[instance.object_id] = instance_index + 1
            if index in indices:
                grouped[instance.object_id].append(instance_index)
    return plate, list(grouped.values())


class OrcaSlicerSlicer(
    BaseSlicer[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        OrcaSliceResult,
        OrcaSlicerModelValidator,
    ]
):
    def compatible_profiles(
        self, printer: str, *, materials: bool
    ) -> list[str]:
        family = self.slicer_settings.profile
        kind = "filament" if materials else "process"
        if family is None:
            vendor = ORCA["machine"][printer]
            names = [
                key.removeprefix(f"{kind}:")
                for key in bundle("orca", vendor)
                if key.startswith(f"{kind}:")
            ]
        else:
            system = get_orca_slicer_system_files()[family]
            entries = system.filament_list if materials else system.process_list
            names = []
            for entry in entries:
                try:
                    type(self.slicer_settings).model_validate(
                        {"filaments": [entry.name]}
                        if materials
                        else {"process": entry.name}
                    )
                except ValidationError:
                    # Older family manifests include entries outside their public settings.
                    continue
                names.append(entry.name)
        machine = orca_profile(family, printer, "machine", printer)
        matches: list[str] = []
        for name in names:
            profile = orca_profile(family, printer, kind, name)
            if profile.get("instantiation") != "true":
                continue
            allowed = profile.get("compatible_printers")
            if allowed and printer not in allowed:
                continue
            if not allowed and profile.get("compatible_printers_condition"):
                with save_json_temporary(machine, profile, {}) as files:
                    result = orca.check_profile_compatibility(
                        "{}", [str(path) for path in files], printer, name, [""]
                    )
                if not result.checked or result.errors:
                    continue
            matches.append(name)
        return matches

    def preview_model(
        self, file: Path, *, settings: ModelPreviewSettings | None = None
    ) -> ModelPreview:
        settings = settings or ModelPreviewSettings()
        palette: list[str] = []
        prusa_project = False
        if settings.material_colors:
            if file.suffix.lower() != THREE_MF_EXTENSION:
                raise ValueError("Material colors require a 3MF project")
            slots = inspect_3mf_structure(file).material_slots or []
            sources = {slot.source for slot in slots}
            if len(sources) > 1:
                raise ValueError(
                    "The 3MF project has conflicting material settings"
                )
            prusa_project = Project3MFSource.PRUSA in sources
            palette = [""] * max((slot.slot for slot in slots), default=0)
            for slot in slots:
                palette[slot.slot - 1] = slot.color or ""
        arguments = (
            str(file.resolve()),
            settings.width,
            settings.height,
            settings.view,
            settings.background,
            settings.model_color,
        )
        with orca_errors():
            if settings.material_colors:
                data = orca.render_model_png(
                    *arguments, True, palette, prusa_project
                )
            else:
                data = orca.render_model_png(*arguments)
        return ModelPreview(
            width=settings.width,
            height=settings.height,
            view=settings.view,
            material_colors="rendered"
            if settings.material_colors
            else "not_rendered",
            data=data,
        )

    def prepare_mesh(self, file: Path) -> OrcaMeshBuilder:
        return OrcaMeshBuilder(self, file)

    def save_prepared_mesh(
        self,
        file: Path,
        output_file_path: Path,
        operations: list[MeshOperation],
    ) -> OrcaPreparedMesh:
        if (
            file.suffix.lower() not in STEP_SUFFIXES | {STL_SUFFIX}
            or output_file_path.suffix.lower() != STL_SUFFIX
        ):
            raise ValueError(
                "Mesh preparation requires an STL or STEP input and an STL output"
            )
        files, _ = self._before_slice(file)
        output = output_file_path.absolute()
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        with TemporaryDirectory(dir=output.parent) as directory:
            temporary = Path(directory) / "mesh.stl"
            with native_errors(NativeSlicerError):
                native = orca.prepare_mesh(
                    str(files[0].resolve()),
                    str(temporary),
                    operations,
                )
            geometry = ModelInfo.model_validate(
                native.info, from_attributes=True
            )
            transform = TypeAdapter(TransformMatrix).validate_python(
                native.transform
            )
            os.link(temporary, output)
        return OrcaPreparedMesh(
            output_path=output, geometry=geometry, transform=transform
        )

    def validate_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        _, plate_instances = project_plate(files, effective.plate_id)
        profile_checked = False
        profile_errors: list[str] = []
        with generate_orca_slicer_slice_files(effective) as profiles:
            with native_errors(NativeSlicerError):
                priorities = self.priority_profiles(profiles, settings)
                if (
                    all(profiles)
                    and effective.printer
                    and effective.process
                    and effective.filaments
                    and not any(
                        file.suffix.lower() == THREE_MF_EXTENSION
                        for file in files
                    )
                ):
                    compatibility = orca.check_profile_compatibility(
                        self.options_configuration(settings, profiles),
                        [str(file.resolve()) for file in profiles if file],
                        effective.printer,
                        effective.process,
                        list(effective.filaments),
                    )
                    profile_checked = compatibility.checked
                    profile_errors = compatibility.errors
                result = orca.validate_configuration(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(settings, profiles),
                    [str(file.resolve()) for file in profiles if file],
                    native_transforms(effective.transform_options),
                    PrintTechnology.FDM,
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    sum(file is not None for file in profiles[2:]),
                    native_material_assignments(effective.material_assignments),
                    effective.plate_id or 0,
                    plate_instances,
                    priorities,
                    self.filament_option_keys(settings),
                )
        return ConfigurationValidation.from_native(
            result, profile_checked, profile_errors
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
        effective = (
            self.slicer_settings.model_copy(deep=True)
            if settings is None
            else merge_settings(self.slicer_settings, settings)
        )
        explicit = self.slicer_settings.model_fields_set | (
            settings.model_fields_set if settings is not None else set()
        )
        default_filaments = (
            type(self.slicer_settings)
            .model_fields["filaments"]
            .get_default(call_default_factory=True)
        )
        if self.slicer_settings.filaments != default_filaments:
            explicit.add("filaments")
        if "printer" in explicit and effective.printer:
            machine = orca_profile(
                effective.profile,
                effective.printer,
                "machine",
                effective.printer,
            )
            updates = effective.model_dump(exclude_unset=True)
            updates["profile"] = effective.profile
            updates["printer"] = effective.printer
            if "process" not in explicit:
                process = machine.get("default_print_profile")
                if not isinstance(process, str) or not process:
                    raise ValueError(
                        f"Provide process profile for {effective.printer}"
                    )
                updates["process"] = process
            if "filaments" not in explicit:
                filaments = machine.get("default_filament_profile")
                if not isinstance(filaments, list) or not filaments:
                    raise ValueError(
                        f"Provide material profiles for {effective.printer}"
                    )
                updates["filaments"] = filaments
            effective = type(effective).model_validate(updates)
        return effective

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> OrcaPrintEstimate:
        return self.run_estimate(*files, settings=settings)[0]

    def run_estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None,
        report_profiles: bool = False,
    ) -> tuple[OrcaPrintEstimate, str, str]:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        plate, plate_instances = project_plate(files, effective.plate_id)
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            configuration = self.options_configuration(
                settings,
                profiles,
                default_profiles=report_profiles
                and all(
                    file.suffix.lower() != THREE_MF_EXTENSION for file in files
                ),
            )
            with orca_errors():
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    configuration,
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    PrintTechnology.FDM,
                    "",
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    sum(file is not None for file in profiles[2:]),
                    native_material_assignments(effective.material_assignments),
                    effective.plate_id or 0,
                    plate_instances,
                    self.priority_profiles(profiles, settings),
                    self.filament_option_keys(settings),
                )
        estimate = native_estimate(result.estimate, plate)

        return estimate, configuration, result.settings_json

    def resolve_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> OrcaConfiguration:
        estimate, configuration, snapshot = self.run_estimate(
            *files, settings=settings, report_profiles=True
        )
        effective = PrintOptions.model_validate_json(snapshot)
        requested = PrintOptions.model_validate_json(
            configuration, strict=False
        )
        sources: dict[str, Literal["instance", "operation", "profile"]] = (
            dict.fromkeys(requested.model_fields_set, "profile")
        )
        overridden: set[str] = set()
        for source, layer in (
            ("instance", self.slicer_settings),
            ("operation", settings),
        ):
            if layer is None:
                continue
            for group in (
                layer.process_options,
                layer.filament_options,
                layer.options,
            ):
                if group is None:
                    continue
                keys = (
                    group.model_fields_set
                    if isinstance(group, PrintOptions)
                    else group.to_dict().keys()
                )
                for key in keys & requested.model_fields_set:
                    if sources[key] != "profile":
                        overridden.add(key)
                    sources[key] = (
                        "instance" if source == "instance" else "operation"
                    )
        shared = self.filament_option_keys(settings)
        observed = effective.model_dump(mode="json", exclude_unset=True)
        conflicts: list[str] = []
        for key, value in requested.model_dump(
            mode="json", exclude_unset=True
        ).items():
            actual = observed.get(key)
            if (
                key in shared
                and isinstance(value, list)
                and isinstance(actual, list)
                and actual
            ):
                value = value * len(actual)
            if actual != value:
                conflicts.append(key)
        return OrcaConfiguration(
            estimate=estimate,
            requested=requested,
            effective=effective,
            sources=sources,
            overridden=sorted(overridden),
            conflicts=sorted(conflicts),
        )

    def _slice(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> OrcaSliceResult:
        effective = self.resolve_settings(settings)
        plate, plate_instances = project_plate(files, effective.plate_id)
        directory = effective.outputdir or Path(gettempdir())
        suffix = GCODE_3MF_SUFFIX if effective.gcode_3mf else ".gcode"
        if effective.gcode_3mf and not hasattr(orca, "GCODE_3MF"):
            raise ValueError(
                "Rebuild the OrcaSlicer binding for G-code 3MF export"
            )
        output = (directory / f"{uuid4().hex}{suffix}").resolve()
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with orca_errors():
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(
                        settings,
                        profiles,
                        default_profiles=effective.gcode_3mf
                        and all(
                            file.suffix.lower() != THREE_MF_EXTENSION
                            for file in files
                        ),
                    ),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    PrintTechnology.FDM,
                    str(output),
                    str(ORCA_SLICER_SYSTEM_PATH) if effective.gcode_3mf else "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    sum(file is not None for file in profiles[2:]),
                    native_material_assignments(effective.material_assignments),
                    effective.plate_id or 0,
                    plate_instances,
                    self.priority_profiles(profiles, settings),
                    self.filament_option_keys(settings),
                )
        estimate = native_estimate(result.estimate, plate)
        warnings = [
            warning.model_copy(deep=True) for warning in estimate.warnings
        ]
        if effective.gcode_3mf:
            with ZipFile(result.output_path) as archive:
                for plate_info in read_saved_estimates(archive) or ():
                    for warning in plate_info.warnings:
                        existing = next(
                            (
                                item
                                for item in warnings
                                if item.plate_id == warning.plate_id
                                and item.code == warning.code
                                and item.level == warning.level
                                and item.message == warning.message
                            ),
                            None,
                        )
                        if existing is None:
                            warnings.append(warning)
                        elif warning.source not in existing.sources:
                            existing.sources.append(warning.source)
        return OrcaSliceResult(
            warnings=warnings,
            estimate=estimate,
            output_path=Path(result.output_path),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )

    def priority_profiles(
        self,
        profiles: tuple[Path | None, ...],
        settings: OrcaSlicerSliceSettingsType | None,
    ) -> list[int]:
        if not all(profiles):
            return []
        fields = {
            field
            for layer in (self.slicer_settings, settings)
            if layer is not None
            for field in ("printer", "process", "filaments")
            if field in layer.model_fields_set
            and getattr(layer, field) is not None
        }
        default_filaments = (
            type(self.slicer_settings)
            .model_fields["filaments"]
            .get_default(call_default_factory=True)
        )
        if self.slicer_settings.filaments != default_filaments:
            fields.add("filaments")
        result = []
        if "printer" in fields:
            result.append(0)
        if "process" in fields:
            result.append(1)
        if "filaments" in fields:
            result.extend(range(2, len(profiles)))
        return result

    def filament_option_keys(
        self, settings: OrcaSlicerSliceSettingsType | None
    ) -> list[str]:
        keys: set[str] = set()
        for layer in (self.slicer_settings, settings):
            if layer is not None:
                if layer.process_options is not None:
                    keys.difference_update(layer.process_options.to_dict())
                if layer.filament_options is not None:
                    for key, value in layer.filament_options.to_dict().items():
                        if isinstance(value, list) and len(value) > 1:
                            keys.discard(key)
                        else:
                            keys.add(key)
                if layer.options is not None:
                    keys.difference_update(layer.options.model_fields_set)
        return sorted(keys)

    def options_configuration(
        self,
        settings: OrcaSlicerSliceSettingsType | None,
        profiles: tuple[Path | None, ...] = (),
        *,
        default_profiles: bool = False,
    ) -> str:
        options = {}
        if profiles:
            effective = self.resolve_settings(settings)
            priorities = self.priority_profiles(profiles, settings)
            if 0 in priorities and effective.printer is not None:
                options["printer_settings_id"] = effective.printer
            if (
                default_profiles or 1 in priorities
            ) and effective.process is not None:
                options["print_settings_id"] = effective.process
            if (
                default_profiles or 2 in priorities
            ) and effective.filaments is not None:
                options["filament_settings_id"] = effective.filaments
                options["filament_ids"] = [
                    TypeAdapter(str | None).validate_python(
                        json.loads(path.read_text()).get("filament_id")
                    )
                    or ""
                    for path in profiles[2:]
                    if path is not None
                ]
        for layer in (self.slicer_settings, settings):
            if layer is not None:
                for group in (layer.process_options, layer.filament_options):
                    if group is not None:
                        options.update(group.to_dict())
                if layer.options is not None:
                    options.update(
                        layer.options.model_dump(
                            mode="json",
                            exclude_unset=True,
                            exclude=set(BaseSlicerSchema.model_fields),
                        )
                    )
        return json.dumps(options)

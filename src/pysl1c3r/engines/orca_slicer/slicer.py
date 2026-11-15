import json
import math
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from uuid import uuid4

from PIL import Image
from pydantic import FilePath, JsonValue, TypeAdapter, validate_call

from pysl1c3r.core import BuildPlateExceededError, InvalidSlicerSettingsError
from pysl1c3r.core.schema.mixin import BaseSlicerSchema
from pysl1c3r.engines.base import BaseSlicer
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
from pysl1c3r.schemas.engines.model_info import ModelInfo
from pysl1c3r.schemas.engines.model_preview import (
    ModelPreview,
    ModelPreviewSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaPreparedMesh,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
    TransformMatrix,
)
from pysl1c3r.schemas.engines.orca_slicer.estimate import (
    OrcaEstimateResult,
    OrcaPrintEstimate,
    OrcaSliceResult,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.output import Result
from pysl1c3r.schemas.engines.orca_slicer.plate_result import (
    OrcaPlateEstimate,
    OrcaPlateSliceResult,
)
from pysl1c3r.schemas.engines.project_3mf import Project3MFMaterialConfiguration
from pysl1c3r.utils.project_3mf import read_3mf_material_configuration

from . import orca
from .errors import orca_errors
from .model_validator import OrcaSlicerModelValidator
from .plate import PROJECT_EXTENSION, validate_orca_plate
from .slice_files import generate_orca_slicer_slice_files

__all__ = ["OrcaSlicerSlicer"]

STL_EXTENSION = ".stl"
MESH_PREPARATION_EXTENSIONS = frozenset((STL_EXTENSION, ".step", ".stp"))


def native_material_assignments(
    assignments: list[OrcaMaterialAssignment] | None,
) -> list[orca.MaterialAssignment]:
    return [
        orca.MaterialAssignment(
            item.object_index, item.part_index, item.filament_slot
        )
        for item in assignments or []
    ]


def filament_slot_errors(
    options: PrintOptions | None,
    filament_count: int,
    process_profile: Path | None,
    *,
    explicit_profiles: bool = False,
) -> list[ConfigurationError]:
    options = options or PrintOptions()
    profile_count = filament_count
    errors: list[ConfigurationError] = []
    if "filament_diameter" in options.model_fields_set:
        filament_count = len(options.filament_diameter)
        if (
            explicit_profiles or profile_count > 1
        ) and filament_count != profile_count:
            errors.append(
                ConfigurationError(
                    setting="filament_diameter",
                    message="Filament diameters must match the number of filament profiles",
                )
            )
    if filament_count == 0:
        return errors
    selections = (
        ("support_filament", options.support_filament),
        ("support_interface_filament", options.support_interface_filament),
        ("inner_wall_filament_id", options.inner_wall_filament_id),
        ("outer_wall_filament_id", options.outer_wall_filament_id),
        ("bottom_surface_filament_id", options.bottom_surface_filament_id),
        ("top_surface_filament_id", options.top_surface_filament_id),
        ("internal_solid_filament_id", options.internal_solid_filament_id),
        ("sparse_infill_filament_id", options.sparse_infill_filament_id),
        ("wipe_tower_filament", options.wipe_tower_filament),
    )
    profile = (
        TypeAdapter(dict[str, JsonValue]).validate_json(
            process_profile.read_text()
        )
        if process_profile is not None
        else {}
    )
    for name, slot in selections:
        if name not in options.model_fields_set and name in profile:
            slot = TypeAdapter(int).validate_python(profile[name])
        if slot > filament_count:
            errors.append(
                ConfigurationError(
                    setting=name,
                    message=f"Filament slot {slot} exceeds {filament_count} profiles",
                )
            )
    return errors


def project_material_configuration(
    file: Path,
    settings: OrcaSlicerSlicerSettingsType,
    options: PrintOptions,
    printer_profile: Path | None,
) -> Project3MFMaterialConfiguration:
    try:
        project = read_3mf_material_configuration(
            file, overridden=options.model_fields_set - {"filament_colour"}
        )
    except ValueError as error:
        raise InvalidSlicerSettingsError(
            None, f"Invalid project material settings: {error}", [], {}
        ) from error
    if project is None:
        return Project3MFMaterialConfiguration()
    project_colours = project.filament_colour or []
    missing_matrix = (
        max(len(project_colours), len(options.filament_colour)) > 1
        and project.flush_volumes_matrix is None
    )
    changed_colours = (
        "filament_colour" in options.model_fields_set
        and bool(options.filament_colour)
        and options.filament_colour != project_colours
        and project.flush_volumes_matrix is not None
    )
    if "flush_volumes_matrix" not in options.model_fields_set and (
        missing_matrix or changed_colours
    ):
        raise InvalidSlicerSettingsError(
            None,
            "Project colors require an explicit purge matrix",
            [],
            {},
        )
    if project.flush_volumes_matrix is None and all(
        values is None
        for values in (project.flush_multiplier, project.flush_multiplier_fast)
    ):
        return project
    slots = (
        len(options.filament_diameter)
        if "filament_diameter" in options.model_fields_set
        else len(settings.filaments or options.filament_diameter)
    )
    nozzles = options.nozzle_diameter
    if "nozzle_diameter" not in options.model_fields_set and printer_profile:
        printer = TypeAdapter(dict[str, JsonValue]).validate_json(
            printer_profile.read_text()
        )
        if "nozzle_diameter" in printer:
            nozzles = TypeAdapter(list[float]).validate_python(
                printer["nozzle_diameter"]
            )
    if project.flush_volumes_matrix is not None and (
        len(project.flush_volumes_matrix) != slots * slots * len(nozzles)
    ):
        raise InvalidSlicerSettingsError(
            None,
            "Project purge matrix does not match the selected filaments and nozzles",
            [],
            {},
        )
    for name, values in (
        ("purge multiplier", project.flush_multiplier),
        ("fast purge multiplier", project.flush_multiplier_fast),
    ):
        if values is not None and len(values) != len(nozzles):
            raise InvalidSlicerSettingsError(
                None,
                f"Project {name} does not match the selected nozzles",
                [],
                {},
            )
    return project


def project_material_configurations(
    files: tuple[Path, ...],
    settings: OrcaSlicerSlicerSettingsType,
    options: PrintOptions,
    printer_profile: Path | None,
) -> Project3MFMaterialConfiguration:
    merged = Project3MFMaterialConfiguration()
    for file in files:
        if file.suffix.lower() != PROJECT_EXTENSION:
            continue
        project = project_material_configuration(
            file, settings, options, printer_profile
        )
        values = project.model_dump(exclude_unset=True, exclude_none=True)
        current = merged.model_dump(exclude_unset=True, exclude_none=True)
        for name, value in values.items():
            if (
                name not in options.model_fields_set
                and name in current
                and current[name] != value
            ):
                raise InvalidSlicerSettingsError(
                    None,
                    f"Projects have conflicting {name}; override it explicitly",
                    [],
                    {},
                )
        merged = Project3MFMaterialConfiguration.model_validate(
            current | values
        )
    return merged


class OrcaSlicerSlicer(
    BaseSlicer[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        OrcaSliceResult,
        OrcaSlicerModelValidator,
    ]
):
    def validate_model_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        if effective.plate_id is not None:
            if len(files) != 1:
                raise ValueError("Plate selection requires one 3MF project")
            validate_orca_plate(files[0], effective.plate_id)
        report = self.validate_configuration(settings=settings)
        if not report.valid:
            return report
        errors = list(report.errors)
        try:
            with generate_orca_slicer_slice_files(effective) as profiles:
                with orca_errors():
                    result = orca.run(
                        [str(file.resolve()) for file in files],
                        self.options_configuration(
                            settings,
                            process_profile=profiles[1],
                            printer_profile=profiles[0],
                            files=files,
                        ),
                        [
                            str(profile.resolve())
                            for profile in profiles
                            if profile
                        ],
                        native_transforms(effective.transform_options),
                        "fdm",
                        "",
                        "",
                        self.slicer_settings.threads,
                        self.slicer_settings.release_memory,
                        effective.plate_id or 0,
                        sum(profile is not None for profile in profiles[2:]),
                        True,
                        native_material_assignments(
                            effective.material_assignments
                        ),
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
        except InvalidSlicerSettingsError as error:
            errors.append(
                ConfigurationError(message=error.detail or str(error))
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

    def validate_configuration(
        self, *, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        effective = self.resolve_settings(settings)
        with generate_orca_slicer_slice_files(effective) as profiles:
            options_json = self.options_configuration(
                settings, validate_slots=False
            )
            slot_errors = filament_slot_errors(
                PrintOptions.model_validate_json(options_json),
                len(effective.filaments or []),
                profiles[1],
                explicit_profiles=(
                    "filaments" in self.slicer_settings.model_fields_set
                    or (
                        settings is not None
                        and "filaments" in settings.model_fields_set
                    )
                ),
            )
            profile_paths = [
                str(profile.resolve()) for profile in profiles if profile
            ]
            with orca_errors():
                native_errors = orca.validate_orca_configuration(
                    options_json,
                    profile_paths,
                    sum(profile is not None for profile in profiles[2:]),
                )
                compatibility = None
                if (
                    all(profiles)
                    and effective.printer
                    and effective.process
                    and effective.filaments
                ):
                    compatibility = orca.check_orca_profile_compatibility(
                        options_json,
                        profile_paths,
                        effective.printer,
                        effective.process,
                        [str(filament) for filament in effective.filaments],
                    )
        errors = slot_errors + [
            ConfigurationError(setting=setting, message=message)
            for setting, message in native_errors.items()
        ]
        if compatibility is not None:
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

    @validate_call
    def preview_model(
        self, file: FilePath, *, settings: ModelPreviewSettings | None = None
    ) -> ModelPreview:
        self._model_validator.model_info.info(file)
        settings = settings or ModelPreviewSettings()
        if settings.plate_id is not None:
            validate_orca_plate(file, settings.plate_id)
        with orca_errors():
            pixels = orca.render_model_pixels(
                str(file.resolve()),
                settings.width,
                settings.height,
                settings.view,
                settings.background,
                settings.plate_id or 0,
                settings.object_index,
                settings.instance_index,
            )
        image = Image.frombytes(
            "RGBA", (settings.width, settings.height), pixels
        )
        output = BytesIO()
        image.save(output, format="PNG")
        return ModelPreview(
            width=settings.width,
            height=settings.height,
            view=settings.view,
            plate_id=settings.plate_id,
            object_index=settings.object_index,
            instance_index=settings.instance_index,
            data=output.getvalue(),
        )

    def validate_build_volume(
        self, file: Path, *, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> BuildVolumeValidation:
        effective = self.resolve_settings(settings)
        if effective.plate_id is not None:
            validate_orca_plate(file, effective.plate_id)
        self._model_validator.validate(file)
        transforms = native_transforms(effective.transform_options)
        if effective.transform_options and effective.transform_options.arrange:
            raise ValueError(
                "Build volume validation does not support arrangement"
            )
        with generate_orca_slicer_slice_files(effective) as profiles:
            with orca_errors():
                fits = orca.fits_orca_build_volume(
                    str(file.resolve()),
                    self.options_configuration(
                        settings,
                        process_profile=profiles[1],
                        printer_profile=profiles[0],
                        files=(file,),
                    ),
                    [str(profile.resolve()) for profile in profiles if profile],
                    sum(profile is not None for profile in profiles[2:]),
                    transforms,
                    effective.plate_id or 0,
                )
        return BuildVolumeValidation(
            fits=fits,
            checked=("bed_shape", "max_print_height", "excluded_areas"),
        )

    def prepare_mesh(
        self,
        file: Path,
        *,
        output_file_path: Path,
        auto_orient: bool = True,
        rotate_z: float = 0,
    ) -> OrcaPreparedMesh:
        if (
            file.suffix.lower() not in MESH_PREPARATION_EXTENSIONS
            or output_file_path.suffix.lower() != STL_EXTENSION
        ):
            raise ValueError(
                "Mesh preparation requires an STL or STEP input and an STL output"
            )
        if not math.isfinite(rotate_z):
            raise ValueError("Rotation must be finite")
        files, _ = self._before_slice(file)
        output = output_file_path.absolute()
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        with TemporaryDirectory(dir=output.parent) as directory:
            temporary = Path(directory) / f"mesh{STL_EXTENSION}"
            with orca_errors():
                native = orca.prepare_mesh(
                    str(files[0].resolve()),
                    str(temporary),
                    auto_orient,
                    rotate_z,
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
    ) -> OrcaEstimateResult:
        files, settings = self._before_slice(*files, settings=settings)
        effective = self.resolve_settings(settings)
        if effective.plate_id is not None:
            if len(files) != 1:
                raise ValueError("Plate selection requires one 3MF project")
            validate_orca_plate(files[0], effective.plate_id)
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with orca_errors():
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(
                        settings,
                        process_profile=profiles[1],
                        printer_profile=profiles[0],
                        files=files,
                    ),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
                    "",
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    effective.plate_id or 0,
                    sum(profile is not None for profile in profiles[2:]),
                    False,
                    native_material_assignments(effective.material_assignments),
                )
        estimate = OrcaEstimateResult.from_result(Result.model_validate(result))
        if effective.plate_id is not None:
            return OrcaPlateEstimate(
                **estimate.model_dump(), plate_id=effective.plate_id
            )
        return estimate

    def _slice(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> OrcaSliceResult:
        effective = self.resolve_settings(settings)
        if effective.plate_id is not None:
            if len(files) != 1:
                raise ValueError("Plate selection requires one 3MF project")
            validate_orca_plate(files[0], effective.plate_id)
        directory = effective.outputdir or Path(gettempdir())
        output = (directory / f"{uuid4().hex}.gcode").resolve()
        transforms_json = native_transforms(effective.transform_options)
        with generate_orca_slicer_slice_files(effective) as profiles:
            with orca_errors():
                result = orca.run(
                    [str(file.resolve()) for file in files],
                    self.options_configuration(
                        settings,
                        process_profile=profiles[1],
                        printer_profile=profiles[0],
                        files=files,
                    ),
                    [str(file.resolve()) for file in profiles if file],
                    transforms_json,
                    "fdm",
                    str(output),
                    "",
                    self.slicer_settings.threads,
                    self.slicer_settings.release_memory,
                    effective.plate_id or 0,
                    sum(profile is not None for profile in profiles[2:]),
                    False,
                    native_material_assignments(effective.material_assignments),
                )
        result_data = OrcaSliceResult(
            estimate=OrcaPrintEstimate.model_validate(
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
        self,
        settings: OrcaSlicerSliceSettingsType | None,
        *,
        validate_slots: bool = True,
        process_profile: Path | None = None,
        printer_profile: Path | None = None,
        files: tuple[Path, ...] = (),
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
        effective = self.resolve_settings(settings)
        if files:
            project = project_material_configurations(
                files,
                effective,
                PrintOptions.model_validate(options),
                printer_profile,
            )
            options = (
                project.model_dump(exclude_unset=True, exclude_none=True)
                | options
            )
        if validate_slots and (
            slot_errors := filament_slot_errors(
                PrintOptions.model_validate(options),
                len(effective.filaments or []),
                process_profile,
                explicit_profiles=(
                    "filaments" in self.slicer_settings.model_fields_set
                    or (
                        settings is not None
                        and "filaments" in settings.model_fields_set
                    )
                ),
            )
        ):
            error = slot_errors[0]
            raise InvalidSlicerSettingsError(
                None, f"{error.setting}: {error.message}", [], {}
            )
        for slot in effective.slot_filament_options or []:
            if slot is not None:
                conflicts = options.keys() & slot.to_dict().keys()
                if conflicts:
                    raise InvalidSlicerSettingsError(
                        None,
                        "Slot filament overrides conflict with PrintOptions: "
                        + ", ".join(sorted(conflicts)),
                        [],
                        {},
                    )
        return json.dumps(options)

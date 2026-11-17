from contextlib import contextmanager
from pathlib import Path

from pydantic import JsonValue, TypeAdapter

from pysl1c3r.core import (
    ORCA_SLICER_SAFE_PROCESS_DEFAULTS,
    ORCA_SLICER_SYSTEM_PATH,
    InvalidSlicerSettingsError,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from pysl1c3r.core.schema.orca_slicer import (
    OrcaSlicerMachineModelData,
    OrcaSlicerMachinePresetData,
)
from pysl1c3r.schemas.engines.orca_slicer.settings.mixin import (
    BaseOrcaSlicerSettings,
)
from pysl1c3r.utils import save_json_temporary

from . import orca

__all__ = [
    "apply_filament_overrides",
    "apply_process_overrides",
    "generate_orca_slicer_slice_files",
]

PROFILE_JSON = TypeAdapter(dict[str, JsonValue])


def apply_filament_overrides(
    filament_dicts: list[dict[str, JsonValue]],
    slicer_settings: BaseOrcaSlicerSettings,
) -> list[dict[str, JsonValue]]:
    """Apply common and per-slot overrides in filament order."""
    slot_options = slicer_settings.slot_filament_options
    if slot_options is not None and len(slot_options) != len(filament_dicts):
        raise InvalidSlicerSettingsError(
            None,
            "Filament slot overrides must match the number of filament profiles",
            [],
            {},
        )
    common = (
        PROFILE_JSON.validate_python(slicer_settings.filament_options.to_dict())
        if slicer_settings.filament_options is not None
        and slicer_settings.filament_options.has_overrides
        else {}
    )
    if len(filament_dicts) > 1:
        for name, value in common.items():
            if isinstance(value, list) and len(value) not in (
                1,
                len(filament_dicts),
            ):
                raise InvalidSlicerSettingsError(
                    None,
                    f"{name} requires one value or one value per filament profile",
                    [],
                    {},
                )
    result = []
    for index, filament in enumerate(filament_dicts):
        common_slot = {
            name: [value[index]]
            if len(filament_dicts) > 1
            and isinstance(value, list)
            and len(value) > 1
            else value
            for name, value in common.items()
        }
        options = slot_options[index] if slot_options is not None else None
        slot = (
            PROFILE_JSON.validate_python(options.to_dict()) if options else {}
        )
        for name, value in slot.items():
            if isinstance(value, list) and len(value) != 1:
                raise InvalidSlicerSettingsError(
                    None,
                    f"Filament slot {index + 1}: {name} requires exactly one value",
                    [],
                    {},
                )
        result.append({**filament, **common_slot, **slot})
    return result


def apply_process_overrides(
    process_dict: dict[str, JsonValue],
    slicer_settings: BaseOrcaSlicerSettings,
) -> dict[str, JsonValue]:
    """Apply process option overrides to the resolved profile."""
    if (
        slicer_settings.process_options is None
        or not slicer_settings.process_options.has_overrides
    ):
        return process_dict

    result = process_dict.copy()
    result.update(
        PROFILE_JSON.validate_python(slicer_settings.process_options.to_dict())
    )
    return result


@contextmanager
def generate_orca_slicer_slice_files(
    slicer_settings: BaseOrcaSlicerSettings,
    *,
    base_path: Path = ORCA_SLICER_SYSTEM_PATH,
):
    """Create temporary JSON profiles for the native Orca binding."""
    orca_slicer_system_files = get_orca_slicer_system_files()
    if (
        not slicer_settings.profile
        or not slicer_settings.printer
        or not slicer_settings.process
        or not slicer_settings.filaments
    ):
        if slicer_settings.slot_filament_options is not None:
            raise InvalidSlicerSettingsError(
                None,
                "Filament slot overrides require full printer, process and filament profiles",
                [],
                {},
            )
        # No full profile specified. If process_options have overrides, generate
        # a minimal process JSON with safe defaults so that embedded STL settings
        # (e.g. use_relative_e_distances=1) are overridden by our values.
        if (
            slicer_settings.process_options is not None
            and slicer_settings.process_options.has_overrides
        ):
            process_dict = PROFILE_JSON.validate_python(
                ORCA_SLICER_SAFE_PROCESS_DEFAULTS
            )
            process_dict.update(
                PROFILE_JSON.validate_python(
                    slicer_settings.process_options.to_dict()
                )
            )
            with save_json_temporary(process_dict) as (process_file,):
                yield None, process_file, None, None
        else:
            yield None, None, None, None
        return

    printer_dict = PROFILE_JSON.validate_python(
        generate_inherits_system_file(
            Path(base_path, slicer_settings.profile.value),
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_machine_path[slicer_settings.printer],
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_machine_path,
        )
    )
    printer = OrcaSlicerMachinePresetData.model_validate(
        printer_dict
        | (
            slicer_settings.options.model_dump(
                include={"printer_model", "default_bed_type"},
                exclude_unset=True,
            )
            if slicer_settings.options is not None
            else {}
        )
    )
    model_entry = next(
        (
            item
            for item in orca_slicer_system_files[
                slicer_settings.profile
            ].machine_model_list
            if item.name == printer.printer_model
        ),
        None,
    )
    model_id = (
        OrcaSlicerMachineModelData.model_validate_json(
            (
                base_path / slicer_settings.profile.value / model_entry.sub_path
            ).read_text()
        ).model_id
        if model_entry is not None
        else ""
    )
    printer_dict["curr_bed_type"] = orca.resolve_orca_bed_type(
        printer.printer_model, model_id, printer.default_bed_type
    )

    process_dict = PROFILE_JSON.validate_python(
        generate_inherits_system_file(
            Path(base_path, slicer_settings.profile.value),
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_process_path[slicer_settings.process],
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_process_path,
        )
    )
    process_dict = apply_process_overrides(process_dict, slicer_settings)

    filament_dicts = [
        PROFILE_JSON.validate_python(
            generate_inherits_system_file(
                Path(base_path, slicer_settings.profile.value),
                orca_slicer_system_files[
                    slicer_settings.profile
                ].map_name_filament_path[x],
                orca_slicer_system_files[
                    slicer_settings.profile
                ].map_name_filament_path,
            )
        )
        for x in slicer_settings.filaments
    ]
    filament_dicts = apply_filament_overrides(filament_dicts, slicer_settings)

    with save_json_temporary(
        printer_dict,
        process_dict,
        *filament_dicts,
    ) as files:
        yield files

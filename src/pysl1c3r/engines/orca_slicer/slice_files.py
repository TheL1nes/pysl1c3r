from contextlib import contextmanager
from enum import Enum
from pathlib import Path

from pydantic import JsonValue

from pysl1c3r.core import (
    ORCA_SLICER_SAFE_PROCESS_DEFAULTS,
    ORCA_SLICER_SYSTEM_PATH,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from pysl1c3r.schemas.engines.orca_slicer.settings.mixin import (
    BaseOrcaSlicerSettings,
)
from pysl1c3r.utils import save_json_temporary

__all__ = [
    "apply_filament_overrides",
    "apply_process_overrides",
    "generate_orca_slicer_slice_files",
]


def apply_filament_overrides[
    P: Enum,
    Printer: str,
    Filament: str,
    Process: str,
    Value,
](
    filament_dicts: list[dict[str, Value]],
    slicer_settings: BaseOrcaSlicerSettings[P, Printer, Filament, Process],
) -> list[dict[str, Value]] | list[dict[str, JsonValue]]:
    """Apply filament option overrides to all filament configuration dicts.

    Args:
        filament_dicts: The resolved filament configurations
        slicer_settings: The slicer settings containing optional filament_options

    Returns:
        Updated filament dicts with overrides applied to each one
    """
    if (
        slicer_settings.filament_options is None
        or not slicer_settings.filament_options.has_overrides
    ):
        return filament_dicts

    overrides = slicer_settings.filament_options.to_dict()
    return [{**fd, **overrides} for fd in filament_dicts]


def apply_process_overrides[
    P: Enum,
    Printer: str,
    Filament: str,
    Process: str,
    Value,
](
    process_dict: dict[str, Value],
    slicer_settings: BaseOrcaSlicerSettings[P, Printer, Filament, Process],
) -> dict[str, Value] | dict[str, JsonValue]:
    """Apply process option overrides to the process configuration dict.

    Args:
        process_dict: The resolved process configuration from generate_inherits_system_file
        slicer_settings: The slicer settings containing optional process_options

    Returns:
        Updated process dict with overrides applied
    """
    if (
        slicer_settings.process_options is None
        or not slicer_settings.process_options.has_overrides
    ):
        return process_dict

    # Merge overrides into process dict (overrides win)
    result = process_dict.copy()
    result.update(slicer_settings.process_options.to_dict())
    return result


@contextmanager
def generate_orca_slicer_slice_files(
    slicer_settings: BaseOrcaSlicerSettings,
    *,
    base_path: Path = ORCA_SLICER_SYSTEM_PATH,
):
    """Generate temporary JSON config files for OrcaSlicer CLI.

    Args:
        slicer_settings: The slicer settings containing profile/printer/process/filaments
                         and optional process_options for parameter overrides
        base_path: Base path to OrcaSlicer system files

    Yields:
        Tuple of (printer_json_path, process_json_path, *filament_json_paths)
    """
    orca_slicer_system_files = get_orca_slicer_system_files()
    if (
        not slicer_settings.profile
        or not slicer_settings.printer
        or not slicer_settings.process
        or not slicer_settings.filaments
    ):
        # No full profile specified. If process_options have overrides, generate
        # a minimal process JSON with safe defaults so that embedded STL settings
        # (e.g. use_relative_e_distances=1) are overridden by our values.
        if (
            slicer_settings.process_options is not None
            and slicer_settings.process_options.has_overrides
        ):
            process_dict = {**ORCA_SLICER_SAFE_PROCESS_DEFAULTS}
            process_dict.update(slicer_settings.process_options.to_dict())
            with save_json_temporary(process_dict) as (process_file,):
                yield None, process_file, None, None
        else:
            yield None, None, None, None
        return

    # Generate printer config (no overrides)
    printer_dict = generate_inherits_system_file(
        Path(base_path, slicer_settings.profile.value),
        orca_slicer_system_files[slicer_settings.profile].map_name_machine_path[
            slicer_settings.printer
        ],
        orca_slicer_system_files[slicer_settings.profile].map_name_machine_path,
    )

    # Generate process config with optional overrides
    process_dict = generate_inherits_system_file(
        Path(base_path, slicer_settings.profile.value),
        orca_slicer_system_files[slicer_settings.profile].map_name_process_path[
            slicer_settings.process
        ],
        orca_slicer_system_files[slicer_settings.profile].map_name_process_path,
    )
    # Apply process option overrides if present
    process_dict = apply_process_overrides(process_dict, slicer_settings)

    # Generate filament configs with optional overrides
    filament_dicts = [
        generate_inherits_system_file(
            Path(base_path, slicer_settings.profile.value),
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_filament_path[x],
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_filament_path,
        )
        for x in slicer_settings.filaments
    ]
    # Apply filament option overrides if present
    filament_dicts = apply_filament_overrides(filament_dicts, slicer_settings)

    with save_json_temporary(
        printer_dict,
        process_dict,
        *filament_dicts,
    ) as files:
        yield files

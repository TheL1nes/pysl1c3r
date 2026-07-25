from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from slicer_engine.core import (
    ORCA_SLICER_SAFE_PROCESS_DEFAULTS,
    ORCA_SLICER_SYSTEM_PATH,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from slicer_engine.core.schema.orca_slicer import BaseOrcaSlicerPresetOptions
from slicer_engine.schemas.engines.orca_slicer.settings.mixin import (
    BaseOrcaSlicerSettings,
)
from slicer_engine.utils import save_json_temporary

__all__ = ["generate_orca_slicer_slice_files", "override_preset"]


def override_preset(
    preset: dict[str, Any],
    options: BaseOrcaSlicerPresetOptions | None,
) -> dict[str, Any]:
    """Return ``preset`` with ``options`` merged in; overrides win."""
    if options is None or not options.has_overrides:
        return preset
    return {**preset, **options.to_preset_overrides()}


def _standalone_process_preset(
    options: BaseOrcaSlicerPresetOptions,
) -> dict[str, Any]:
    """A process preset for a slice with no printer profile selected.

    Without one, the settings embedded in the model file (notably
    ``use_relative_e_distances``) are what OrcaSlicer would otherwise use, so
    the overrides are layered onto the safe defaults instead.
    """
    return override_preset(dict(ORCA_SLICER_SAFE_PROCESS_DEFAULTS), options)


@asynccontextmanager
async def generate_orca_slicer_slice_files(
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
        options = slicer_settings.process_options
        if options is None or not options.has_overrides:
            yield None, None, None, None
            return
        async with save_json_temporary(_standalone_process_preset(options)) as (
            process_file,
        ):
            yield None, process_file, None, None
        return

    system_files = orca_slicer_system_files[slicer_settings.profile]
    profile_path = Path(base_path, slicer_settings.profile.value)

    printer_dict = override_preset(
        generate_inherits_system_file(
            profile_path,
            system_files.map_name_machine_path[slicer_settings.printer],
            system_files.map_name_machine_path,
        ),
        slicer_settings.machine_options,
    )
    process_dict = override_preset(
        generate_inherits_system_file(
            profile_path,
            system_files.map_name_process_path[slicer_settings.process],
            system_files.map_name_process_path,
        ),
        slicer_settings.process_options,
    )
    filament_dicts = [
        override_preset(
            generate_inherits_system_file(
                profile_path,
                system_files.map_name_filament_path[filament],
                system_files.map_name_filament_path,
            ),
            slicer_settings.filament_options,
        )
        for filament in slicer_settings.filaments
    ]

    async with save_json_temporary(
        printer_dict,
        process_dict,
        *filament_dicts,
    ) as files:
        yield files

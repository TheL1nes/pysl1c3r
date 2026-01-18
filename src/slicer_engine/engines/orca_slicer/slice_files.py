from contextlib import asynccontextmanager
from pathlib import Path

from slicer_engine.core import (
    ORCA_SLICER_SYSTEM_PATH,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from slicer_engine.schemas.engines.orca_slicer.settings.mixin import (
    BaseOrcaSlicerSettings,
)
from slicer_engine.utils import save_json_temporary

__all__ = ["generate_orca_slicer_slice_files"]


@asynccontextmanager
async def generate_orca_slicer_slice_files(
    slicer_settings: BaseOrcaSlicerSettings,
    *,
    base_path: Path = ORCA_SLICER_SYSTEM_PATH,
):
    orca_slicer_system_files = get_orca_slicer_system_files()
    if (
        not slicer_settings.profile
        or not slicer_settings.printer
        or not slicer_settings.process
        or not slicer_settings.filaments
    ):
        yield None, None, None, None
        return
    async with save_json_temporary(
        generate_inherits_system_file(
            Path(base_path, slicer_settings.profile.value),
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_machine_path[slicer_settings.printer],
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_machine_path,
        ),
        generate_inherits_system_file(
            Path(base_path, slicer_settings.profile.value),
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_process_path[slicer_settings.process],
            orca_slicer_system_files[
                slicer_settings.profile
            ].map_name_process_path,
        ),
        *(
            generate_inherits_system_file(
                Path(
                    base_path,
                    slicer_settings.profile.value,
                ),
                orca_slicer_system_files[
                    slicer_settings.profile
                ].map_name_filament_path[x],
                orca_slicer_system_files[
                    slicer_settings.profile
                ].map_name_filament_path,
            )
            for x in slicer_settings.filaments
        ),
    ) as files:
        yield files

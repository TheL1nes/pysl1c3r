from pathlib import Path

import aiofiles
from pydantic import FilePath, validate_call

from slicer_engine.core import Export3MFError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.schemas.engines.orca_slicer import (
    ActionsOptions,
    InputOptions,
    OrcaSlicerSlicerSettingsType,
)
from slicer_engine.utils import (
    generate_cli_args_for_slicer,
    run_exec,
)

from .model_validator import (
    OrcaSlicerModelValidator,
)
from .slice_files import (
    generate_orca_slicer_slice_files,
)


class OrcaSlicerProjectExporter(
    BaseProjectExporter[OrcaSlicerSlicerSettingsType, OrcaSlicerModelValidator]
):
    @validate_call
    async def export(self, *files: Path, output_file_path: Path) -> FilePath:
        output_file_path = output_file_path.resolve()

        if not output_file_path.parent.exists():
            raise FileNotFoundError("Does not exists dir")

        async with generate_orca_slicer_slice_files(self.slicer_settings) as (
            printer_file,
            process_file,
            *filament_files,
        ):
            async with aiofiles.tempfile.TemporaryDirectory() as tmpdir:
                status_code, stdout, stderr = await run_exec(
                    self.slicer_settings.slicer_path,
                    *generate_cli_args_for_slicer(
                        InputOptions(
                            load_filaments=(
                                f
                                if (
                                    f := [
                                        x
                                        for x in filament_files
                                        if x is not None
                                    ]
                                )
                                else None
                            ),
                            load_settings=[printer_file, process_file]
                            if printer_file and process_file
                            else None,
                        ),
                        ActionsOptions(export_3mf=output_file_path.resolve()),
                        *(x.resolve() for x in files),
                    ),
                    cwd=tmpdir,
                )
            if status_code != 0:
                raise Export3MFError(status_code, stderr, None, stdout)
        return output_file_path.resolve()

from pathlib import Path
from typing import Generic, TypeVar

from pydantic import FilePath, validate_call

from slicer_engine.core import Export3MFError
from slicer_engine.core.schema.engines import BaseSlicerSettings
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.engines.common.model_validator import CommonModelValidator
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.model_info import (
    PSModelInfomation,
)
from slicer_engine.schemas.engines.prusa_slicer.options import (
    OtherOptions,
)
from slicer_engine.utils import (
    generate_cli_args_for_slicer,
    run_exec,
)

__all__ = ["PSCommonProjectExporter"]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=BaseSlicerSettings)


class PSCommonProjectExporter(
    Generic[SlicerSettingsType],  # noqa: UP046
    BaseProjectExporter[
        SlicerSettingsType,
        CommonModelValidator[PSModelInfomation, SlicerSettingsType],
    ],
):
    """
    Project exporter for PrusaSlicer FDM that exports models to 3MF format.
    """

    @validate_call
    async def export(self, *files: Path, output_file_path: Path) -> FilePath:
        """
        Export the given files to a 3MF project file.

        Args:
            *files: The model files to include in the 3MF export.
            output_file_path: The path where the 3MF file will be saved.

        Returns:
            The path to the exported 3MF file.
        """
        output_file_path = output_file_path.resolve()

        if not output_file_path.parent.exists():
            raise FileNotFoundError("Output directory does not exist")

        status_code, stdout, stderr = await run_exec(
            self.slicer_settings.slicer_path,
            *generate_cli_args_for_slicer(
                ActionsOptions(export_3mf=True),
                OtherOptions(
                    output=output_file_path,
                ),
                *(x.resolve() for x in files),
            ),
        )
        if status_code != 0:
            raise Export3MFError(status_code, stderr, None, stdout)
        return output_file_path

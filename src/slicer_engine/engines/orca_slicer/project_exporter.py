from pathlib import Path

from slicer_engine.core.exceptions.common import Export3MFError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.common.project_export import validate_project_output
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
)

from . import orca
from .model_validator import OrcaSlicerModelValidator

__all__ = ["OrcaSlicerProjectExporter"]


class OrcaSlicerProjectExporter(
    BaseProjectExporter[OrcaSlicerSlicerSettingsType, OrcaSlicerModelValidator]
):
    def export(self, *files: Path, output_file_path: Path) -> Path:
        output = output_file_path.resolve()
        if output.suffix.lower() != ".3mf":
            raise ValueError("Project output must be a 3MF file")
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        validate_project_output(files, output)
        with native_errors(Export3MFError):
            orca.export_project(
                [str(file.resolve()) for file in files], str(output)
            )
        return output

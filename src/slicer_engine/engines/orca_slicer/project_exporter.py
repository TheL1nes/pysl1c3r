from pathlib import Path

from slicer_engine.core.exceptions.common import Export3MFError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.common.project_exporter import create_project
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
)
from slicer_engine.schemas.engines.project_3mf import Project3MFCreate

from . import orca
from .model_validator import OrcaSlicerModelValidator

__all__ = ["OrcaSlicerProjectExporter"]


class OrcaSlicerProjectExporter(
    BaseProjectExporter[OrcaSlicerSlicerSettingsType, OrcaSlicerModelValidator]
):
    def create(
        self, project: Project3MFCreate, *, output_file_path: Path
    ) -> Path:
        return create_project(project, output_file_path, orca.create_project)

    def export(self, *files: Path, output_file_path: Path) -> Path:
        output = output_file_path.resolve()
        if output.suffix.lower() != ".3mf":
            raise ValueError("Project output must be a 3MF file")
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        with native_errors(Export3MFError):
            orca.export_project(
                [str(file.resolve()) for file in files], str(output)
            )
        return output

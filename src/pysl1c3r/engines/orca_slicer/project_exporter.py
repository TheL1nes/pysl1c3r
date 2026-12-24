from pathlib import Path

from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.core.exceptions.common import Export3MFError
from pysl1c3r.engines.base import BaseProjectExporter
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.engines.common.project_exporter import create_project
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
)
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate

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
        if output.suffix.lower() != THREE_MF_EXTENSION:
            raise ValueError("Project output must be a 3MF file")
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        with native_errors(Export3MFError):
            orca.export_project(
                [str(file.resolve()) for file in files], str(output)
            )
        return output

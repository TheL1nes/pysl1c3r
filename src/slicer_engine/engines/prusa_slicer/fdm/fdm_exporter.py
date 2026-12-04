from pathlib import Path

from slicer_engine.engines.common.project_exporter import create_project
from slicer_engine.schemas.engines.project_3mf import Project3MFCreate
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSlicerSettings

from .. import prusa
from ..common import PSCommonProjectExporter
from .model_validator import PSFDMModelValidator

__all__ = ["PSFDMProjectExporter"]


class PSFDMProjectExporter(
    PSCommonProjectExporter[PSFDMSlicerSettings, PSFDMModelValidator]
):
    def create(
        self, project: Project3MFCreate, *, output_file_path: Path
    ) -> Path:
        return create_project(project, output_file_path, prusa.create_project)

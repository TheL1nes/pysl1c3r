from pathlib import Path

from pysl1c3r.engines.common.project_exporter import create_project
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSlicerSettings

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

from pathlib import Path

from slicer_engine.core.exceptions.common import Export3MFError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.common.project_export import validate_project_output
from slicer_engine.schemas.engines.dragonfruit.models import (
    EstimateSettings,
)
from slicer_engine.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
)

from . import bindings
from .model_validator import DragonfruitModelValidator

__all__ = ["DragonfruitProjectExporter"]


class DragonfruitProjectExporter(
    BaseProjectExporter[DragonfruitSlicerSettings, DragonfruitModelValidator]
):
    def export(self, *files: Path, output_file_path: Path) -> Path:
        output = output_file_path.resolve()
        if output.suffix.lower() != ".3mf":
            raise ValueError("Project output must be a 3MF file")
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        validate_project_output(files, output)
        estimate_settings = EstimateSettings.model_validate(
            self.slicer_settings.model_dump(
                include=set(EstimateSettings.model_fields)
            )
        )
        with native_errors(Export3MFError):
            bindings.export_project(
                [file.resolve() for file in files],
                estimate_settings.model_dump_json(),
                output,
            )
        return output

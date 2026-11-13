from pathlib import Path
from typing import Generic, TypeVar

from pysl1c3r.core.exceptions.common import Export3MFError
from pysl1c3r.engines.base import BaseProjectExporter, IModelValidator
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.engines.common.project_export import validate_project_output
from pysl1c3r.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)

from .. import prusa

__all__ = ["PSCommonProjectExporter"]


SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)
ModelValidatorType = TypeVar("ModelValidatorType", bound=IModelValidator)


class PSCommonProjectExporter(
    Generic[SlicerSettingsType, ModelValidatorType],  # noqa: UP046
    BaseProjectExporter[SlicerSettingsType, ModelValidatorType],
):
    def export(self, *files: Path, output_file_path: Path) -> Path:
        output = output_file_path.resolve()
        if output.suffix.lower() != ".3mf":
            raise ValueError("Project output must be a 3MF file")
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        validate_project_output(files, output)
        with native_errors(Export3MFError):
            prusa.export_project(
                [str(file.resolve()) for file in files], str(output)
            )
        return output

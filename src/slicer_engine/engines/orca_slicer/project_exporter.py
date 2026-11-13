import os
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

from slicer_engine.core.exceptions.common import Export3MFError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.engines.common.native_errors import native_errors
from slicer_engine.engines.common.project_export import validate_project_output
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerSlicerSettingsType,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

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
            with TemporaryDirectory(dir=output.parent) as directory:
                temporary = Path(directory) / output.name
                orca.export_project(
                    [str(file.resolve()) for file in files], str(temporary)
                )
                try:
                    with ZipFile(temporary) as archive:
                        corrupt = archive.testzip()
                        if corrupt:
                            raise ValueError(
                                f"Corrupt 3MF archive entry: {corrupt}"
                            )
                    project = inspect_3mf_structure(temporary)
                    if not project.objects or not project.instances:
                        raise ValueError(
                            "Exported 3MF contains no model instances"
                        )
                except (
                    BadZipFile,
                    EOFError,
                    KeyError,
                    ParseError,
                    zlib.error,
                ) as error:
                    raise ValueError("Invalid Orca project archive") from error
                os.replace(temporary, output)
        return output

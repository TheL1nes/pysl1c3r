from collections.abc import Callable
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory

from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.core.exceptions.common import Export3MFError
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate

__all__ = ["create_project"]


def create_project(
    project: Project3MFCreate,
    output_file_path: Path,
    native_export: Callable[[str, str], None],
) -> Path:
    output = output_file_path.resolve()
    if output.suffix.lower() != THREE_MF_EXTENSION:
        raise ValueError("Project output must be a 3MF file")
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory) / output.name
        with native_errors(Export3MFError):
            native_export(project.model_dump_json(), str(staged))
        link(staged, output)
    return output

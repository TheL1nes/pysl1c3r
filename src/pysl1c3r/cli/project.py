from os import link
from pathlib import Path
from tempfile import TemporaryDirectory

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
    Slicer,
)
from pysl1c3r.core.consts.common import THREE_MF_EXTENSION

__all__ = ["export_project"]


def export_project(
    engine: DragonfruitSlicer
    | OrcaSlicer
    | PrusaSlicer
    | PrusaSlicerSLA
    | Slicer,
    files: list[Path],
    output: Path,
) -> Path:
    if output.suffix.lower() != THREE_MF_EXTENSION:
        raise ValueError("Project output must be a 3MF file")
    with TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory) / "project.3mf"
        engine.export_project(*files, output_file_path=staged)
        link(staged, output)
    return output

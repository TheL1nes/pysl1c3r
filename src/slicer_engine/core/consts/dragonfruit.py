from pathlib import Path

from slicer_engine.core.types.core import ConstType

__all__ = [
    "DRAGONFRUIT_MESH_SUFFIX",
    "DRAGONFRUIT_POSITIONS_FILE",
    "DRAGONFRUIT_PREVIEW_SUFFIX",
    "DRAGONFRUIT_PROJECT_SUFFIX",
]

DRAGONFRUIT_MESH_SUFFIX: ConstType[str] = ".stl"
DRAGONFRUIT_PROJECT_SUFFIX: ConstType[str] = ".3mf"
DRAGONFRUIT_PREVIEW_SUFFIX: ConstType[str] = ".png"
DRAGONFRUIT_POSITIONS_FILE: ConstType[Path] = Path("positions.bin")

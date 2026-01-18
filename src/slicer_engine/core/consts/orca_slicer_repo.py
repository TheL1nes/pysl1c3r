import os

from slicer_engine.core.types.core import ConstType

__all__ = [
    "DEFAULT_ORCA_SLICER_PATH",
    "DEFAULT_ORCA_SLICER_REPO_LINK_FOR_LINUX",
    "EXECUTABLE_ORCA_SLICER_FILE_NAME",
    "LATEST_ORCA_SLICER_VERSION_FOR_LINUX",
    "LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX",
]


DEFAULT_ORCA_SLICER_REPO_LINK_FOR_LINUX: ConstType[str] = (
    "https://api.github.com/repos/OrcaSlicer/OrcaSlicer/releases"
)
EXECUTABLE_ORCA_SLICER_FILE_NAME: ConstType[str] = (
    "OrcaSlicer-{version}-x86_64.AppImage"
)
LATEST_ORCA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "latest"
LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "v2.3.1"

DEFAULT_ORCA_SLICER_PATH: ConstType[str] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "resources",
    "bin",
)

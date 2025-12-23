import os

from slicer_engine.core.types.core import ConstType

__all__ = [
    "DEFAULT_PRUSA_SLICER_PATH",
    "DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX",
    "EXECUTABLE_PRUSA_SLICER_FILE_NAME",
    "LATEST_PRUSA_SLICER_VERSION_FOR_LINUX",
    "LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX",
]


DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX: ConstType[str] = (
    "https://api.github.com/repos/gneiss15/PrusaSlicer.AppImage/releases"
)
EXECUTABLE_PRUSA_SLICER_FILE_NAME: ConstType[str] = (
    "PrusaSlicer-{version}-x86_64.AppImage"
)
LATEST_PRUSA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "latest"
LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "2.9.4"

DEFAULT_PRUSA_SLICER_PATH: ConstType[str] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "resources",
    "bin",
)

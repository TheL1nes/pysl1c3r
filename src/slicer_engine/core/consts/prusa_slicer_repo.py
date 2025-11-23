import os

__all__ = [
    "DEFAULT_PRUSA_SLICER_PATH",
    "DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX",
    "EXECUTABLE_PRUSA_SLICER_FILE_NAME",
    "LATEST_PRUSA_SLICER_VERSION_FOR_LINUX",
    "LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX",
]


DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX = (
    "https://api.github.com/repos/gneiss15/PrusaSlicer.AppImage/releases"
)
EXECUTABLE_PRUSA_SLICER_FILE_NAME = "PrusaSlicer-{version}-x86_64.AppImage"
LATEST_PRUSA_SLICER_VERSION_FOR_LINUX = "latest"
LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX = "2.9.4"

DEFAULT_PRUSA_SLICER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "resources",
    "bin",
)

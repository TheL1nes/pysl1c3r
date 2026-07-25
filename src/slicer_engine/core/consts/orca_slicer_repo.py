import os

from slicer_engine.core.types.core import ConstType
from slicer_engine.core.types.slicers import SlicerKindEnum

from .slicers import (
    LATEST_TESTED_SLICER_VERSIONS,
    ORCA_SLICER_ASSET_TEMPLATE,
    ORCA_SLICER_RELEASES_URL,
)

__all__ = [
    "DEFAULT_ORCA_SLICER_PATH",
    "DEFAULT_ORCA_SLICER_REPO_LINK_FOR_LINUX",
    "EXECUTABLE_ORCA_SLICER_FILE_NAME",
    "LATEST_ORCA_SLICER_VERSION_FOR_LINUX",
    "LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX",
]


DEFAULT_ORCA_SLICER_REPO_LINK_FOR_LINUX: ConstType[str] = (
    ORCA_SLICER_RELEASES_URL
)
EXECUTABLE_ORCA_SLICER_FILE_NAME: ConstType[str] = ORCA_SLICER_ASSET_TEMPLATE
LATEST_ORCA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "latest"
LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX: ConstType[str] = (
    LATEST_TESTED_SLICER_VERSIONS[SlicerKindEnum.ORCA_SLICER]
)

DEFAULT_ORCA_SLICER_PATH: ConstType[str] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "resources",
    "bin",
)

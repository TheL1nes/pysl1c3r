import os

from slicer_engine.core.types.core import ConstType
from slicer_engine.core.types.slicers import SlicerKindEnum

from .slicers import (
    LATEST_TESTED_SLICER_VERSIONS,
    PRUSA_SLICER_ASSET_TEMPLATE,
    PRUSA_SLICER_RELEASES_URL,
)

__all__ = [
    "DEFAULT_PRUSA_SLICER_PATH",
    "DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX",
    "EXECUTABLE_PRUSA_SLICER_FILE_NAME",
    "LATEST_PRUSA_SLICER_VERSION_FOR_LINUX",
    "LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX",
]


DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX: ConstType[str] = (
    PRUSA_SLICER_RELEASES_URL
)
EXECUTABLE_PRUSA_SLICER_FILE_NAME: ConstType[str] = PRUSA_SLICER_ASSET_TEMPLATE
LATEST_PRUSA_SLICER_VERSION_FOR_LINUX: ConstType[str] = "latest"
LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX: ConstType[str] = (
    LATEST_TESTED_SLICER_VERSIONS[SlicerKindEnum.PRUSA_SLICER]
)

DEFAULT_PRUSA_SLICER_PATH: ConstType[str] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "resources",
    "bin",
)

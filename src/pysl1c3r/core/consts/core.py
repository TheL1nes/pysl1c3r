import os
from pathlib import Path

from pysl1c3r.core.types.core import ConstType

__all__ = ["ONE_DAY_IN_SECONDS", "PATH_TO_RESOURCES"]

ONE_DAY_IN_SECONDS = 86_400


PATH_TO_RESOURCES: ConstType[Path] = Path(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "resources"
)

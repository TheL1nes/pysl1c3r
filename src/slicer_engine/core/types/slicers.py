from enum import Enum
from typing import NamedTuple

__all__ = ["SlicerKindEnum", "SlicerPlatformSpec"]


class SlicerKindEnum(str, Enum):
    PRUSA_SLICER = "PrusaSlicer"
    ORCA_SLICER = "OrcaSlicer"


class SlicerPlatformSpec(NamedTuple):
    executable_names: tuple[str, ...]
    install_dir_templates: tuple[str, ...] = ()
    bundle_exec_subdir: str = ""
    app_bundle_names: tuple[str, ...] = ()
    download_asset_template: str | None = None
    releases_api_url: str | None = None
    install_hint: str = ""

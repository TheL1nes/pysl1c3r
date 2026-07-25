from enum import Enum
from typing import NamedTuple

__all__ = ["SlicerKindEnum", "SlicerPlatformSpec"]


class SlicerKindEnum(str, Enum):
    PRUSA_SLICER = "PrusaSlicer"
    ORCA_SLICER = "OrcaSlicer"


# NamedTuple, not pydantic: core.schema.mixin imports the partially-initialised
# core package, so core.consts (which builds the spec table) must not reach into
# core.schema.
class SlicerPlatformSpec(NamedTuple):
    executable_names: tuple[str, ...]
    path_lookup_names: tuple[str, ...]
    install_dir_templates: tuple[str, ...] = ()
    bundle_exec_subdir: str = ""
    app_bundle_names: tuple[str, ...] = ()
    sandboxed_dir_templates: tuple[str, ...] = ()
    download_asset_template: str | None = None
    releases_api_url: str | None = None
    install_help_url: str = ""
    install_hint: str = ""

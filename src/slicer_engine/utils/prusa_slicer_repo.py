"""Back-compat shim.

Discovery and downloading moved to :mod:`slicer_engine.utils.slicer_discovery`,
:mod:`slicer_engine.utils.slicer_download` and
:mod:`slicer_engine.utils.slicer_resolver`, which handle macOS and Windows too.
"""

import warnings
from pathlib import Path

from slicer_engine.core import (
    LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    SlicerKindEnum,
    slicer_bin_cache_dir,
)

from .slicer_download import download_slicer
from .slicer_resolver import get_prusa_slicer

__all__ = ["download_prusa_slicer_for_linux", "get_prusa_slicer"]


def download_prusa_slicer_for_linux(
    *,
    version: str = LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    dest: str | Path | None = None,
) -> str:
    """Deprecated: use ``resolve_slicer`` or ``download_slicer`` instead.

    ``dest`` now defaults to the user cache directory rather than the installed
    package directory, which may be read-only.
    """
    warnings.warn(
        "download_prusa_slicer_for_linux() is deprecated; use "
        "slicer_engine.utils.resolve_slicer() or download_slicer().",
        DeprecationWarning,
        stacklevel=2,
    )
    return str(
        download_slicer(
            SlicerKindEnum.PRUSA_SLICER,
            version=version,
            dest=slicer_bin_cache_dir() if dest is None else Path(dest),
        )
    )

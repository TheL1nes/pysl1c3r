"""Executable discovery shared by the engine wrappers.

Explicit settings still take precedence. Environment overrides fail closed;
managed downloaders are used only when no platform installation is selected.
"""

import os
import platform
from pathlib import Path

from uvtools.core import (
    DEFAULT_UV_TOOLS_PATH,
    EXECUTABLE_UV_TOOLS_FILE_NAME,
    LATEST_TESTED_UV_TOOLS_VERSION_FOR_LINUX,
)
from uvtools.utils import get_uv_tools

from .orca_slicer_repo import get_orca_slicer
from .prusa_slicer_repo import get_prusa_slicer

__all__ = [
    "resolve_orca_slicer_path",
    "resolve_prusa_slicer_path",
    "resolve_uv_tools_path",
]

_LINUX_ORCA_SLICER_PATH = Path("/opt/lfapi/orca/AppRun")
_MACOS_ORCA_SLICER_PATH = Path(
    "/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer"
)
_MACOS_PRUSA_SLICER_PATHS = (
    Path("/Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer"),
    Path(
        "/Applications/Original Prusa Drivers/PrusaSlicer.app/Contents/"
        "MacOS/PrusaSlicer"
    ),
)
_UV_VERSION = LATEST_TESTED_UV_TOOLS_VERSION_FOR_LINUX.lstrip("v")
_BUNDLED_UV_TOOLS_PATHS = tuple(
    Path(DEFAULT_UV_TOOLS_PATH)
    / EXECUTABLE_UV_TOOLS_FILE_NAME.format_map({"version": version})
    for version in (_UV_VERSION, f"v{_UV_VERSION}")
)


def _is_executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def _require_executable(path: Path, source: str) -> Path:
    if not _is_executable(path):
        raise FileNotFoundError(
            f"Executable configured via {source} is missing or not executable: {path}"
        )
    return path


def _environment_path(variable: str) -> Path | None:
    configured = os.environ.get(variable)
    return (
        _require_executable(Path(configured).expanduser(), variable)
        if configured
        else None
    )


def resolve_orca_slicer_path() -> Path:
    if configured := _environment_path("ORCA_SLICER_PATH"):
        return configured
    system = platform.system()
    if system == "Darwin":
        return _require_executable(
            _MACOS_ORCA_SLICER_PATH, "the default macOS application path"
        )
    if system == "Linux" and _LINUX_ORCA_SLICER_PATH.exists():
        return _require_executable(
            _LINUX_ORCA_SLICER_PATH, "the image-bundled Orca AppDir"
        )
    return get_orca_slicer()


def resolve_prusa_slicer_path() -> Path:
    if configured := _environment_path("PRUSA_SLICER_PATH"):
        return configured
    if platform.system() == "Darwin":
        for path in _MACOS_PRUSA_SLICER_PATHS:
            if _is_executable(path):
                return path
        raise FileNotFoundError(
            "PrusaSlicer executable is missing or not executable. Searched: "
            + ", ".join(map(str, _MACOS_PRUSA_SLICER_PATHS))
        )
    return get_prusa_slicer()


def resolve_uv_tools_path() -> Path:
    if configured := _environment_path("UV_TOOLS_PATH"):
        return configured
    if platform.system() == "Linux":
        for path in _BUNDLED_UV_TOOLS_PATHS:
            if _is_executable(path):
                return path
    return Path(get_uv_tools())

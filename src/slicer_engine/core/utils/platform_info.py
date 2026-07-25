import os
import platform
import sys
from collections.abc import Mapping
from functools import cache
from pathlib import Path

from slicer_engine.core.consts.platform_info import (
    ENV_SLICER_ENGINE_CACHE_DIR,
    SLICER_ENGINE_CACHE_DIRNAME,
)
from slicer_engine.core.exceptions.discovery import UnsupportedPlatformError
from slicer_engine.core.types.platform_info import ArchEnum, OSFamilyEnum

__all__ = [
    "current_arch",
    "current_os",
    "slicer_bin_cache_dir",
    "user_cache_dir",
]

_ARCH_ALIASES: dict[str, ArchEnum] = {
    "x86_64": ArchEnum.X86_64,
    "x86-64": ArchEnum.X86_64,
    "amd64": ArchEnum.X86_64,
    "x64": ArchEnum.X86_64,
    "arm64": ArchEnum.ARM64,
    "aarch64": ArchEnum.ARM64,
}


def _normalise_platform(value: str) -> OSFamilyEnum | None:
    if value.startswith("linux"):
        return OSFamilyEnum.LINUX
    if value == "darwin":
        return OSFamilyEnum.MACOS
    if value in ("win32", "cygwin", "msys"):
        return OSFamilyEnum.WINDOWS
    return None


def _normalise_machine(value: str) -> ArchEnum:
    return _ARCH_ALIASES.get(value.strip().lower(), ArchEnum.UNKNOWN)


@cache
def current_os() -> OSFamilyEnum:
    os_family = _normalise_platform(sys.platform)
    if os_family is None:
        raise UnsupportedPlatformError(
            reason=(
                f"Unrecognised platform {sys.platform!r}. slicer-engine "
                "supports Linux, macOS and Windows."
            )
        )
    return os_family


@cache
def current_arch() -> ArchEnum:
    return _normalise_machine(platform.machine())


def user_cache_dir(
    *,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    env = os.environ if env is None else env
    if override := env.get(ENV_SLICER_ENGINE_CACHE_DIR):
        return Path(override)

    os_family = current_os() if os_family is None else os_family
    match os_family:
        case OSFamilyEnum.WINDOWS:
            local_app_data = env.get("LOCALAPPDATA")
            root = (
                Path(local_app_data)
                if local_app_data
                else Path.home() / "AppData" / "Local"
            )
            return root / SLICER_ENGINE_CACHE_DIRNAME / "Cache"
        case OSFamilyEnum.MACOS:
            return (
                Path.home() / "Library" / "Caches" / SLICER_ENGINE_CACHE_DIRNAME
            )
        case _:
            xdg_cache_home = env.get("XDG_CACHE_HOME")
            root = (
                Path(xdg_cache_home)
                if xdg_cache_home
                else Path.home() / ".cache"
            )
            return root / SLICER_ENGINE_CACHE_DIRNAME


def slicer_bin_cache_dir(
    *,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    return user_cache_dir(os_family=os_family, env=env) / "bin"

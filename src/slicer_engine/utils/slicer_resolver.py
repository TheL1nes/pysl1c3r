from functools import cache
from pathlib import Path

from slicer_engine.core import (
    DEFAULT_ORCA_SLICER_PATH,
    DEFAULT_PRUSA_SLICER_PATH,
    LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
    LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
    LATEST_TESTED_SLICER_VERSIONS,
    SLICER_ENV_VARS,
    SLICER_SETTINGS_HINTS,
    SLICER_SPECS,
    UNSUPPORTED_SLICER_PLATFORMS,
    ArchEnum,
    OSFamilyEnum,
    SlicerKindEnum,
    SlicerNotFoundError,
    UnsupportedPlatformError,
    current_arch,
    current_os,
    slicer_bin_cache_dir,
)

from .slicer_discovery import find_slicer_binary
from .slicer_download import download_slicer
from .slicer_version import warn_on_version_mismatch

__all__ = ["get_orca_slicer", "get_prusa_slicer", "resolve_slicer"]

_BUNDLED_DIRS: dict[SlicerKindEnum, str] = {
    SlicerKindEnum.PRUSA_SLICER: DEFAULT_PRUSA_SLICER_PATH,
    SlicerKindEnum.ORCA_SLICER: DEFAULT_ORCA_SLICER_PATH,
}


@cache
def resolve_slicer(
    kind: SlicerKindEnum,
    *,
    version: str | None = None,
    allow_download: bool = True,
    cache_dir: Path | None = None,
    verify_version: bool = True,
) -> Path:
    os_family = current_os()
    arch = current_arch()
    version = version or LATEST_TESTED_SLICER_VERSIONS[kind]

    if reason := UNSUPPORTED_SLICER_PLATFORMS.get((kind, os_family)):
        raise UnsupportedPlatformError(
            kind=kind, os_family=os_family, arch=arch, reason=reason
        )

    spec = SLICER_SPECS.get((kind, os_family))
    if spec is None:
        raise UnsupportedPlatformError(
            kind=kind,
            os_family=os_family,
            arch=arch,
            reason=(
                f"slicer-engine has no {kind.value} configuration for "
                f"{os_family.value}."
            ),
        )

    cache_dir = (
        slicer_bin_cache_dir(os_family=os_family)
        if cache_dir is None
        else Path(cache_dir)
    )
    path, trace = find_slicer_binary(
        kind,
        version=version,
        os_family=os_family,
        cache_dir=cache_dir,
        bundled_dir=Path(_BUNDLED_DIRS[kind]),
    )
    env_vars = SLICER_ENV_VARS.get(kind, ())
    if path is not None:
        if verify_version:
            warn_on_version_mismatch(
                path, kind, version, env_vars[0] if env_vars else ""
            )
        return path

    can_download = (
        os_family is OSFamilyEnum.LINUX
        and arch is ArchEnum.X86_64
        and spec.releases_api_url is not None
    )
    if can_download and allow_download:
        return download_slicer(kind, version=version, dest=cache_dir)

    trace = [*trace, ("auto-download", _download_skip_reason(os_family, arch))]
    raise SlicerNotFoundError(
        kind=kind,
        os_family=os_family,
        arch=arch,
        spec=spec,
        trace=trace,
        env_var=env_vars[0] if env_vars else "",
        settings_hint=SLICER_SETTINGS_HINTS.get(kind, ""),
        version=version,
    )


def _download_skip_reason(os_family: OSFamilyEnum, arch: ArchEnum) -> str:
    if os_family is not OSFamilyEnum.LINUX:
        return f"not attempted, {os_family.value} is not auto-downloadable"
    if arch is not ArchEnum.X86_64:
        return f"not attempted, no {arch.value} build is published"
    return "disabled"


def get_prusa_slicer(
    *,
    version: str = LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
    dest: str | Path | None = None,
) -> Path:
    return resolve_slicer(
        SlicerKindEnum.PRUSA_SLICER,
        version=version,
        cache_dir=Path(dest) if dest is not None else None,
    )


def get_orca_slicer(
    *,
    version: str = LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
    dest: str | Path | None = None,
) -> Path:
    return resolve_slicer(
        SlicerKindEnum.ORCA_SLICER,
        version=version,
        cache_dir=Path(dest) if dest is not None else None,
    )

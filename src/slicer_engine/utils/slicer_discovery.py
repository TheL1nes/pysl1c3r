import os
import re
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath

from slicer_engine.core import (
    SLICER_ENV_VARS,
    SLICER_SPECS,
    OSFamilyEnum,
    SlicerKindEnum,
    SlicerPlatformSpec,
    current_os,
    slicer_bin_cache_dir,
)

__all__ = ["find_slicer_binary"]

_WINDOWS_VAR_RE = re.compile(r"%([^%]+)%")


def _expand_dir(
    template: str, *, os_family: OSFamilyEnum, env: Mapping[str, str]
) -> Path | None:
    if template.startswith("~"):
        home = env.get(
            "USERPROFILE" if os_family is OSFamilyEnum.WINDOWS else "HOME"
        )
        if not home:
            return None
        template = home + template[1:]

    if os_family is OSFamilyEnum.WINDOWS:
        missing = False

        def _substitute(match: re.Match[str]) -> str:
            nonlocal missing
            value = env.get(match.group(1))
            if value is None:
                missing = True
                return ""
            return value

        template = _WINDOWS_VAR_RE.sub(_substitute, template)
        if missing:
            return None

    return Path(template)


def _join(base: Path, *parts: str, os_family: OSFamilyEnum) -> Path:
    pure = (
        PureWindowsPath if os_family is OSFamilyEnum.WINDOWS else PurePosixPath
    )
    return Path(str(pure(base).joinpath(*parts)))


def _executables_under(
    directory: Path, spec: SlicerPlatformSpec, os_family: OSFamilyEnum
) -> Iterator[Path]:
    subdir = (
        spec.bundle_exec_subdir.split("/") if spec.bundle_exec_subdir else ()
    )
    for name in spec.executable_names:
        yield _join(directory, name, os_family=os_family)
    for bundle in spec.app_bundle_names:
        for name in spec.executable_names:
            yield _join(directory, bundle, *subdir, name, os_family=os_family)


def _executables_for_override(
    base: Path, spec: SlicerPlatformSpec, os_family: OSFamilyEnum
) -> Iterator[Path]:
    yield base
    if spec.bundle_exec_subdir:
        subdir = spec.bundle_exec_subdir.split("/")
        for name in spec.executable_names:
            yield _join(base, *subdir, name, os_family=os_family)
    yield from _executables_under(base, spec, os_family)


def _iter_candidates(
    kind: SlicerKindEnum,
    *,
    version: str,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
    cache_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> Iterator[Path]:
    os_family = current_os() if os_family is None else os_family
    env = os.environ if env is None else env
    spec = SLICER_SPECS.get((kind, os_family))
    if spec is None:
        return

    for var in SLICER_ENV_VARS.get(kind, ()):
        if raw := env.get(var):
            yield from _executables_for_override(Path(raw), spec, os_family)

    if spec.download_asset_template:
        asset = spec.download_asset_template.format(version=version)
        if bundled_dir is not None:
            yield bundled_dir / asset
        cache = cache_dir or slicer_bin_cache_dir(os_family=os_family, env=env)
        yield cache / asset

    for template in spec.install_dir_templates:
        if directory := _expand_dir(template, os_family=os_family, env=env):
            yield from _executables_under(directory, spec, os_family)


def _is_runnable(path: Path, os_family: OSFamilyEnum) -> bool:
    if not path.is_file():
        return False
    return os_family is OSFamilyEnum.WINDOWS or os.access(path, os.X_OK)


def find_slicer_binary(
    kind: SlicerKindEnum,
    *,
    version: str,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
    cache_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> tuple[Path | None, Sequence[str]]:
    os_family = current_os() if os_family is None else os_family
    checked: list[str] = []
    for path in _iter_candidates(
        kind,
        version=version,
        os_family=os_family,
        env=env,
        cache_dir=cache_dir,
        bundled_dir=bundled_dir,
    ):
        if str(path) in checked:
            continue
        checked.append(str(path))
        if _is_runnable(path, os_family):
            return path, checked
    return None, checked

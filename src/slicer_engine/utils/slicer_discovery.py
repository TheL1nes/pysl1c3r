import os
import re
import shutil
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import NamedTuple, Self

from slicer_engine.core import (
    SLICER_ENV_VARS,
    SLICER_SPECS,
    OSFamilyEnum,
    SlicerKindEnum,
    SlicerPlatformSpec,
    current_os,
    slicer_bin_cache_dir,
)

__all__ = [
    "SlicerCandidate",
    "find_slicer_binary",
    "iter_slicer_candidates",
    "prefer_console_variant",
]

_WINDOWS_VAR_RE = re.compile(r"%([^%]+)%")


class SlicerCandidate(NamedTuple):
    source: str
    path: Path | None = None
    selectable: bool = True
    note: str = ""

    @classmethod
    def unavailable(cls, source: str, note: str) -> Self:
        return cls(source, None, False, note)

    @classmethod
    def rejected(cls, source: str, path: Path, note: str) -> Self:
        return cls(source, path, False, note)


def _home(os_family: OSFamilyEnum, env: Mapping[str, str]) -> Path | None:
    key = "USERPROFILE" if os_family is OSFamilyEnum.WINDOWS else "HOME"
    if value := env.get(key):
        return Path(value)
    try:
        return Path.home()
    except RuntimeError:
        return None


def _expand_dir(
    template: str, *, os_family: OSFamilyEnum, env: Mapping[str, str]
) -> Path | None:
    if template.startswith("~"):
        home = _home(os_family, env)
        if home is None:
            return None
        template = str(home) + template[1:]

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
    subdir_parts = (
        spec.bundle_exec_subdir.split("/") if spec.bundle_exec_subdir else ()
    )
    for name in spec.executable_names:
        yield _join(directory, name, os_family=os_family)
    for bundle in spec.app_bundle_names:
        for name in spec.executable_names:
            yield _join(
                directory, bundle, *subdir_parts, name, os_family=os_family
            )


def _executables_for_user_path(
    base: Path, spec: SlicerPlatformSpec, os_family: OSFamilyEnum
) -> Iterator[Path]:
    yield base
    if spec.bundle_exec_subdir:
        subdir_parts = spec.bundle_exec_subdir.split("/")
        for name in spec.executable_names:
            yield _join(base, *subdir_parts, name, os_family=os_family)
    yield from _executables_under(base, spec, os_family)


def _env_candidates(
    kind: SlicerKindEnum,
    spec: SlicerPlatformSpec,
    os_family: OSFamilyEnum,
    env: Mapping[str, str],
) -> Iterator[SlicerCandidate]:
    for var in SLICER_ENV_VARS.get(kind, ()):
        raw = env.get(var)
        if not raw:
            yield SlicerCandidate.unavailable(f"${var}", "not set")
            continue
        for path in _executables_for_user_path(Path(raw), spec, os_family):
            yield SlicerCandidate(f"${var} -> {path}", path)


def _stored_candidates(
    spec: SlicerPlatformSpec,
    *,
    version: str,
    os_family: OSFamilyEnum,
    env: Mapping[str, str],
    cache_dir: Path | None,
    bundled_dir: Path | None,
) -> Iterator[SlicerCandidate]:
    if not spec.download_asset_template:
        return
    asset_name = spec.download_asset_template.format(version=version)

    if bundled_dir is not None:
        yield SlicerCandidate("bundled resources/bin", bundled_dir / asset_name)

    cache = (
        slicer_bin_cache_dir(os_family=os_family, env=env)
        if cache_dir is None
        else cache_dir
    )
    yield SlicerCandidate("download cache", cache / asset_name)


def _path_candidates(
    spec: SlicerPlatformSpec, os_family: OSFamilyEnum, env: Mapping[str, str]
) -> Iterator[SlicerCandidate]:
    if os_family is not current_os() or not spec.path_lookup_names:
        return
    found = False
    for name in spec.path_lookup_names:
        if located := shutil.which(name, path=env.get("PATH")):
            yield SlicerCandidate(f"PATH ({name})", Path(located))
            found = True
    if not found:
        names = ", ".join(spec.path_lookup_names)
        yield SlicerCandidate.unavailable(f"PATH: {names}", "not on PATH")


def _install_dir_candidates(
    spec: SlicerPlatformSpec, os_family: OSFamilyEnum, env: Mapping[str, str]
) -> Iterator[SlicerCandidate]:
    for template in spec.install_dir_templates:
        directory = _expand_dir(template, os_family=os_family, env=env)
        if directory is None:
            continue
        for path in _executables_under(directory, spec, os_family):
            yield SlicerCandidate(str(path), path)


def _sandboxed_candidates(
    spec: SlicerPlatformSpec, os_family: OSFamilyEnum, env: Mapping[str, str]
) -> Iterator[SlicerCandidate]:
    for template in spec.sandboxed_dir_templates:
        directory = _expand_dir(template, os_family=os_family, env=env)
        if directory is None:
            continue
        for name in spec.executable_names:
            path = directory / name
            yield SlicerCandidate.rejected(
                f"{path} (Flatpak/Snap)", path, "sandboxed, cannot read datadir"
            )


def iter_slicer_candidates(
    kind: SlicerKindEnum,
    *,
    version: str,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
    cache_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> Iterator[SlicerCandidate]:
    os_family = current_os() if os_family is None else os_family
    env = os.environ if env is None else env

    spec = SLICER_SPECS.get((kind, os_family))
    if spec is None:
        return

    yield from _env_candidates(kind, spec, os_family, env)
    yield from _stored_candidates(
        spec,
        version=version,
        os_family=os_family,
        env=env,
        cache_dir=cache_dir,
        bundled_dir=bundled_dir,
    )
    yield from _path_candidates(spec, os_family, env)
    yield from _install_dir_candidates(spec, os_family, env)
    yield from _sandboxed_candidates(spec, os_family, env)


def _is_runnable(path: Path, os_family: OSFamilyEnum) -> bool:
    if not path.is_file():
        return False
    if os_family is OSFamilyEnum.WINDOWS:
        return True
    return os.access(path, os.X_OK)


def prefer_console_variant(path: Path, os_family: OSFamilyEnum) -> Path:
    if os_family is not OSFamilyEnum.WINDOWS:
        return path
    stem, suffix = path.stem, path.suffix
    if stem.endswith("-console"):
        return path
    console = path.with_name(f"{stem}-console{suffix}")
    return console if console.is_file() else path


def find_slicer_binary(
    kind: SlicerKindEnum,
    *,
    version: str,
    os_family: OSFamilyEnum | None = None,
    env: Mapping[str, str] | None = None,
    cache_dir: Path | None = None,
    bundled_dir: Path | None = None,
) -> tuple[Path | None, Sequence[tuple[str, str]]]:
    os_family = current_os() if os_family is None else os_family
    trace: list[tuple[str, str]] = []
    seen: set[Path] = set()

    for candidate in iter_slicer_candidates(
        kind,
        version=version,
        os_family=os_family,
        env=env,
        cache_dir=cache_dir,
        bundled_dir=bundled_dir,
    ):
        if candidate.path is None:
            trace.append((candidate.source, candidate.note))
            continue

        if not candidate.selectable:
            present = candidate.path.is_file()
            trace.append(
                (candidate.source, candidate.note if present else "missing")
            )
            continue

        if candidate.path in seen:
            continue
        seen.add(candidate.path)

        if _is_runnable(candidate.path, os_family):
            trace.append((candidate.source, "found"))
            return prefer_console_variant(candidate.path, os_family), trace
        trace.append((candidate.source, "missing"))

    return None, trace

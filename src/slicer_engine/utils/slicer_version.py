import re
import subprocess
import warnings
from functools import cache
from pathlib import Path

from slicer_engine.core import (
    SLICER_VERSION_PATTERNS,
    SLICER_VERSION_PROBE_ARGS,
    SlicerKindEnum,
)

__all__ = [
    "SlicerVersionMismatchWarning",
    "probe_slicer_version",
    "warn_on_version_mismatch",
]

_PROBE_TIMEOUT_SECONDS = 30


class SlicerVersionMismatchWarning(UserWarning): ...


def normalise_version(version: str) -> str:
    return version.strip().removeprefix("v")


@cache
def probe_slicer_version(
    path: Path, kind: SlicerKindEnum
) -> str | None:  # pragma: no cover - needs a real binary
    pattern = SLICER_VERSION_PATTERNS.get(kind)
    if pattern is None:
        return None
    try:
        completed = subprocess.run(
            [str(path), *SLICER_VERSION_PROBE_ARGS],
            capture_output=True,
            timeout=_PROBE_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = completed.stdout.decode("utf-8", errors="replace")
    if not output:
        output = completed.stderr.decode("utf-8", errors="replace")
    match = re.search(pattern, output)
    return match.group(1) if match else None


def warn_on_version_mismatch(
    path: Path, kind: SlicerKindEnum, expected: str, env_var: str = ""
) -> None:
    found = probe_slicer_version(path, kind)
    if found is None or normalise_version(found) == normalise_version(expected):
        return
    hint = (
        f" Point {env_var} at the tested version if result parsing fails."
        if env_var
        else ""
    )
    warnings.warn(
        f"Found {kind.value} {found} at {path}, but slicer-engine is tested "
        f"against {expected}. Slicing results are parsed from that release's "
        f"gcode, so a different version may fail to parse.{hint}",
        SlicerVersionMismatchWarning,
        stacklevel=3,
    )

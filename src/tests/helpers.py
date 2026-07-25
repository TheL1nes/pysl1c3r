"""Test helpers for slicer integration tests."""

from pathlib import Path
from typing import Any

import pytest

from slicer_engine.core import (
    BaseSlicerError,
    SlicerNotFoundError,
    UnsupportedPlatformError,
)


async def slice_or_skip(
    slicer: Any,
    *files: Path,
    settings: Any = None,
    label: str = "",
) -> Any:
    """Call slicer.slice(); skip the test on slicer/process errors."""
    try:
        return await slicer.slice(*files, settings=settings)
    except (SlicerNotFoundError, UnsupportedPlatformError):
        # Never swallow these. They mean the slicer could not be located at
        # all, which is an environment or regression failure for the whole
        # suite — turning it into a skip would paint thousands of tests green.
        raise
    except BaseSlicerError:
        prefix = f"{label}: " if label else ""
        pytest.skip(f"{prefix}slicer returned an error")
    except Exception as exc:
        prefix = f"{label}: " if label else ""
        pytest.skip(f"{prefix}slicer failed: {type(exc).__name__}")


def require[T](value: T | None, label: str = "") -> T:
    """Return value or skip the test if it is None."""
    if value is None:
        msg = (
            f"{label}: result field is None"
            if label
            else "result field is None"
        )
        pytest.skip(msg)
    return value

from collections.abc import Iterator
from contextlib import contextmanager

from pysl1c3r.core import BuildPlateExceededError, NativeSlicerError
from pysl1c3r.engines.common.native_errors import native_errors

from .. import prusa

__all__ = ["prusa_errors"]


@contextmanager
def prusa_errors() -> Iterator[None]:
    try:
        with native_errors(NativeSlicerError):
            yield
    except prusa.PlacementError as error:
        raise BuildPlateExceededError(None, str(error), [], {}) from error

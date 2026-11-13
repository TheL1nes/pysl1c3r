from collections.abc import Iterator
from contextlib import contextmanager

from slicer_engine.core import (
    BuildPlateExceededError,
    NativeSlicerError,
    PlateArrangementUnsupportedError,
    PlateNotFoundError,
)
from slicer_engine.engines.common.native_errors import native_errors

from .. import prusa

__all__ = ["prusa_errors"]


@contextmanager
def prusa_errors() -> Iterator[None]:
    try:
        with native_errors(NativeSlicerError):
            yield
    except prusa.PlateNotFoundError as error:
        raise PlateNotFoundError(None, str(error), [], {}) from error
    except prusa.PlacementError as error:
        raise BuildPlateExceededError(None, str(error), [], {}) from error
    except prusa.PlateArrangementUnsupportedError as error:
        raise PlateArrangementUnsupportedError(
            None, str(error), [], {}
        ) from error

from collections.abc import Iterator
from contextlib import contextmanager

from slicer_engine.core import BaseSlicerError

__all__ = ["native_errors"]


@contextmanager
def native_errors(error_type: type[BaseSlicerError]) -> Iterator[None]:
    try:
        yield
    except (RuntimeError, ValueError, OSError) as error:
        raise error_type(None, str(error), [], {}) from error

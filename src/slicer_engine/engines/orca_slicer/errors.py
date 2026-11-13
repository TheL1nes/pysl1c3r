from collections.abc import Iterator
from contextlib import contextmanager

from slicer_engine.core import (
    BuildPlateExceededError,
    GCodeTemplateError,
    InvalidSlicerSettingsError,
    NativeSlicerError,
    PreviewInstanceNotFoundError,
    PreviewObjectNotFoundError,
    SlicingObjectsError,
)
from slicer_engine.engines.common.native_errors import native_errors

from . import orca

__all__ = ["orca_errors"]


@contextmanager
def orca_errors() -> Iterator[None]:
    try:
        with native_errors(NativeSlicerError):
            yield
    except orca.PlacementError as error:
        raise BuildPlateExceededError(None, str(error), [], {}) from error
    except orca.GCodeTemplateError as error:
        raise GCodeTemplateError(None, str(error), [], {}) from error
    except orca.SlicingObjectsError as error:
        raise SlicingObjectsError(None, str(error), [], {}) from error
    except orca.OrcaConfigurationError as error:
        raise InvalidSlicerSettingsError(None, str(error), [], {}) from error
    except orca.PreviewObjectNotFoundError as error:
        raise PreviewObjectNotFoundError(None, str(error), [], {}) from error
    except orca.PreviewInstanceNotFoundError as error:
        raise PreviewInstanceNotFoundError(None, str(error), [], {}) from error

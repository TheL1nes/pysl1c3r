from collections.abc import Iterator
from contextlib import contextmanager

from pysl1c3r.core import (
    AmbiguousSupportGeometryError,
    BaseSlicerError,
    BuildPlateExceededError,
    EstimateSerializationError,
    InvalidModelGeometryError,
    InvalidSlicerSettingsError,
    ModelReadError,
    ModelWriteError,
    NoSupportContactsError,
    SliceArchiveError,
    SupportCollisionError,
    SupportLimitExceededError,
    SupportProjectionWorkerError,
    SupportScanMissedComponentError,
    SupportScanTooLargeError,
    UnsupportedCtbTimingError,
    UnsupportedLayerPreviewError,
)

from . import bindings

__all__ = ["dragonfruit_errors"]

DRAGONFRUIT_ERRORS: dict[type[Exception], type[BaseSlicerError]] = {
    bindings.AmbiguousSupportGeometryError: AmbiguousSupportGeometryError,
    bindings.BuildPlateExceededError: BuildPlateExceededError,
    bindings.EstimateSerializationError: EstimateSerializationError,
    bindings.InvalidModelGeometryError: InvalidModelGeometryError,
    bindings.InvalidSlicerSettingsError: InvalidSlicerSettingsError,
    bindings.UnsupportedCtbTimingError: UnsupportedCtbTimingError,
    bindings.ModelReadError: ModelReadError,
    bindings.ModelWriteError: ModelWriteError,
    bindings.NoSupportContactsError: NoSupportContactsError,
    bindings.SliceArchiveError: SliceArchiveError,
    bindings.SupportCollisionError: SupportCollisionError,
    bindings.SupportLimitExceededError: SupportLimitExceededError,
    bindings.SupportProjectionWorkerError: SupportProjectionWorkerError,
    bindings.SupportScanMissedComponentError: SupportScanMissedComponentError,
    bindings.SupportScanTooLargeError: SupportScanTooLargeError,
    bindings.UnsupportedLayerPreviewError: UnsupportedLayerPreviewError,
}


@contextmanager
def dragonfruit_errors() -> Iterator[None]:
    try:
        yield
    except tuple(DRAGONFRUIT_ERRORS) as error:
        error_type = DRAGONFRUIT_ERRORS[type(error)]
        raise error_type(None, str(error), [], {}) from error

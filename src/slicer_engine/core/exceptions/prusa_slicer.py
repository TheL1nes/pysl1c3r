from typing import Any

from .common import BaseSlicerError

__all__ = [
    "MAP_PRUSA_SLICER_ERROR",
    "AllObjectsAreOutsideError",
    "EmptyFirstLayerError",
    "InvalidPrusaOptionValueError",
    "ModelToSmallError",
    "NoLayersWereDetectedError",
    "NotExportedResultError",
    "PrusaOptionTechnologyError",
    "PrusaSlicerConfigError",
    "ThePrintIsEmptyError",
    "UnknownPrusaOptionError",
]


class AllObjectsAreOutsideError(BaseSlicerError):
    comment = "All objects are outside of the print volume."


class NotExportedResultError(BaseSlicerError):
    "Not exported result."


class ModelToSmallError(BaseSlicerError):
    "Model To Small."


class NoLayersWereDetectedError(BaseSlicerError):
    comment = "No layers were detected. You might want to repair your STL file(s) or check their size or thickness and retry."


class ThePrintIsEmptyError(BaseSlicerError):
    comment = "The print is empty. The model is not printable with current print settings."


class EmptyFirstLayerError(BaseSlicerError):
    comment = "There is an object with no extrusions in the first layer."


MAP_PRUSA_SLICER_ERROR: dict[str, type[BaseSlicerError]] = {
    x.comment: x
    for x in (
        AllObjectsAreOutsideError,
        NoLayersWereDetectedError,
        ThePrintIsEmptyError,
        EmptyFirstLayerError,
    )
}


class PrusaSlicerConfigError(BaseSlicerError):
    """A configuration problem caught before PrusaSlicer is invoked.

    Worth catching early because PrusaSlicer reports none of these: an unknown
    option is dropped by ``handle_legacy``, and one belonging to the other
    printer technology is dropped by ``finalize_print_config``. Either way the
    slice succeeds using the default value.
    """

    def __init__(
        self,
        detail: str,
        *,
        option: str | None = None,
        status_code: int | None = None,
        slicer_steps: Any = None,
        slicer_warnings: Any = None,
    ) -> None:
        super().__init__(
            status_code, detail, slicer_steps or [], slicer_warnings or {}
        )
        self.option = option

    def __str__(self) -> str:
        prefix = f"{self.option}: " if self.option else ""
        return f"{prefix}{self.detail}"


class UnknownPrusaOptionError(PrusaSlicerConfigError):
    """The option does not exist, or cannot be set from the command line."""


class PrusaOptionTechnologyError(PrusaSlicerConfigError):
    """The option belongs to the other printer technology."""


class InvalidPrusaOptionValueError(PrusaSlicerConfigError):
    """The value is outside the range or enum PrusaSlicer accepts."""

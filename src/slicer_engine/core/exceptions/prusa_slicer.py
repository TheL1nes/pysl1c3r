from .common import BaseSlicerError

__all__ = [
    "MAP_PRUSA_SLICER_ERROR",
    "AllObjectsAreOutsideError",
    "EmptyFirstLayerError",
    "ModelToSmallError",
    "NoLayersWereDetectedError",
    "NotExportedResultError",
    "PlateArrangementUnsupportedError",
    "PlateNotFoundError",
    "ThePrintIsEmptyError",
]


class AllObjectsAreOutsideError(BaseSlicerError):
    comment = "All objects are outside of the print volume."


class PlateNotFoundError(BaseSlicerError):
    """The requested Prusa plate is empty or does not exist."""


class PlateArrangementUnsupportedError(BaseSlicerError):
    """Arranging objects on a selected Prusa plate is not supported."""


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

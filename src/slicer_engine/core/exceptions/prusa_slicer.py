from typing import Any, ClassVar

__all__ = [
    "MAP_PRUSA_SLICER_ERROR",
    "AllObjectsAreOutsideError",
    "BasePrusaSlicerError",
    "EmptyFirstLayerError",
    "ModelToSmallError",
    "NoLayersWereDetectedError",
    "NotExportedResultError",
    "ThePrintIsEmptyError",
]


class BasePrusaSlicerError(Exception):
    prusa_slicer_comment: ClassVar[str] = ""

    def __init__(
        self,
        status_code: int | None,
        detail: str | None,
        slicer_steps: list[str],
        slicer_warnings: dict[Any, Any],
        *args: object,
    ) -> None:
        super().__init__(
            status_code, detail, slicer_steps, slicer_warnings, *args
        )
        self.status_code = status_code
        self.detail = detail
        self.slicer_steps = slicer_steps
        self.slicer_warnings = slicer_warnings

    def __str__(self):
        return f"Exception from Prusa Slicer (status_code={self.status_code}) ({self.slicer_steps}) ({self.slicer_warnings}): {self.detail}"


class AllObjectsAreOutsideError(BasePrusaSlicerError):
    prusa_slicer_comment = "All objects are outside of the print volume."


class NotExportedResultError(BasePrusaSlicerError):
    "Not exported result."


class ModelToSmallError(BasePrusaSlicerError):
    "Model To Small."


class NoLayersWereDetectedError(BasePrusaSlicerError):
    prusa_slicer_comment = "No layers were detected. You might want to repair your STL file(s) or check their size or thickness and retry."


class ThePrintIsEmptyError(BasePrusaSlicerError):
    prusa_slicer_comment = "The print is empty. The model is not printable with current print settings."


class EmptyFirstLayerError(BasePrusaSlicerError):
    prusa_slicer_comment = (
        "There is an object with no extrusions in the first layer."
    )


MAP_PRUSA_SLICER_ERROR: dict[str, type[BasePrusaSlicerError]] = {
    x.prusa_slicer_comment: x
    for x in (
        AllObjectsAreOutsideError,
        NoLayersWereDetectedError,
        ThePrintIsEmptyError,
        EmptyFirstLayerError,
    )
}

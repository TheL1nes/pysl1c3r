from typing import Any, ClassVar

__all__ = [
    "AmbiguousSupportGeometryError",
    "BaseSlicerError",
    "BuildPlateExceededError",
    "EstimateSerializationError",
    "Export3MFError",
    "GCodeTemplateError",
    "InvalidModelGeometryError",
    "InvalidSlicerSettingsError",
    "LayerPreviewError",
    "ModelReadError",
    "ModelWriteError",
    "NativeSlicerError",
    "NoSupportContactsError",
    "PreviewInstanceNotFoundError",
    "PreviewObjectNotFoundError",
    "SliceArchiveError",
    "SlicingObjectsError",
    "SupportCollisionError",
    "SupportLimitExceededError",
    "SupportProjectionWorkerError",
    "SupportScanMissedComponentError",
    "SupportScanTooLargeError",
    "UnsupportedCtbTimingError",
    "UnsupportedLayerPreviewError",
]


class BaseSlicerError(Exception):
    comment: ClassVar[str] = ""

    def __init__(
        self,
        status_code: int | None,
        detail: str | None,
        slicer_steps: Any,
        slicer_warnings: Any,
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
        return f"Exception from Slicer (status_code={self.status_code}) ({self.slicer_steps}) ({self.slicer_warnings}): {self.detail}"


class Export3MFError(BaseSlicerError):
    comment = "All objects are outside of the print volume."


class ModelReadError(BaseSlicerError):
    """The native backend could not read a supported model."""


class NativeSlicerError(BaseSlicerError):
    """The native backend failed while executing an operation."""


class LayerPreviewError(NativeSlicerError):
    """A layer preview could not be read from the archive."""


class UnsupportedLayerPreviewError(LayerPreviewError):
    """The archive format does not support layer previews."""


class InvalidSlicerSettingsError(NativeSlicerError):
    """The native slicer rejected its configuration."""


class UnsupportedCtbTimingError(InvalidSlicerSettingsError):
    """The CTB version cannot represent the requested timing settings."""


class GCodeTemplateError(NativeSlicerError):
    """One or more G-code templates could not be expanded."""


class SlicingObjectsError(NativeSlicerError):
    """One or more objects could not be sliced."""


class InvalidModelGeometryError(NativeSlicerError):
    """The model geometry is unsuitable for material estimation."""


class ModelWriteError(NativeSlicerError):
    """The prepared model could not be written."""


class SliceArchiveError(NativeSlicerError):
    """The sliced archive could not be generated."""


class EstimateSerializationError(NativeSlicerError):
    """The estimate could not be serialized by the native backend."""


class SupportScanTooLargeError(NativeSlicerError):
    """The support scan exceeds its size limit."""


class AmbiguousSupportGeometryError(NativeSlicerError):
    """The mesh has ambiguous solid intervals during support generation."""


class SupportProjectionWorkerError(NativeSlicerError):
    """A support projection worker failed."""


class SupportScanMissedComponentError(NativeSlicerError):
    """The support scan missed a disconnected component of the mesh."""


class SupportLimitExceededError(NativeSlicerError):
    """The number of required supports exceeds the limit."""


class SupportCollisionError(NativeSlicerError):
    """An island cannot be supported without intersecting the model."""


class NoSupportContactsError(NativeSlicerError):
    """The support scan found no usable contact points."""


class BuildPlateExceededError(NativeSlicerError):
    """The model and its supports do not fit on the build plate."""


class PreviewObjectNotFoundError(NativeSlicerError):
    """The requested preview object does not exist."""


class PreviewInstanceNotFoundError(NativeSlicerError):
    """The requested preview instance does not exist."""

from .common import BaseSlicerError

__all__ = [
    "Export3MFError",
    "OrcaSlicerError",
]


class Export3MFError(BaseSlicerError):
    comment = "All objects are outside of the print volume."


class OrcaSlicerError(BaseSlicerError):
    """Generic error from Orca Slicer for unrecognized errors."""

    pass

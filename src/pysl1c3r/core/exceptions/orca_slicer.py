from .common import BaseSlicerError

__all__ = [
    "OrcaSlicerError",
]


class OrcaSlicerError(BaseSlicerError):
    """Generic error from Orca Slicer for unrecognized errors."""

    pass

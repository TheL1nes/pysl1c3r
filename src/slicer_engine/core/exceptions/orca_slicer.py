from .common import BaseSlicerError

__all__ = [
    "Export3MFError",
]


class Export3MFError(BaseSlicerError):
    comment = "All objects are outside of the print volume."

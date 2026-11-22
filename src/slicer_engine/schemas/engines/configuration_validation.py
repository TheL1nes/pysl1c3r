from typing import Literal

from slicer_engine.core import BaseSlicerResult

__all__ = ["ConfigurationValidation"]


class ConfigurationValidation(BaseSlicerResult):
    fits: bool
    print_checked: bool
    error: str
    skipped: tuple[
        Literal[
            "geometry",
            "height",
            "print_configuration",
            "profile_compatibility",
            "supports",
            "vendor_metadata",
        ],
        ...,
    ] = ()

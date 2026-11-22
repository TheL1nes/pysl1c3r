from typing import Literal

from slicer_engine.core import BaseSlicerResult

__all__ = ["ConfigurationValidation"]


class ConfigurationValidation(BaseSlicerResult):
    fits: bool
    model_checked: bool
    print_checked: bool
    error: str
    skipped: tuple[
        Literal[
            "geometry",
            "build_volume",
            "height",
            "print_configuration",
            "profile_compatibility",
            "supports",
            "vendor_metadata",
        ],
        ...,
    ] = ()

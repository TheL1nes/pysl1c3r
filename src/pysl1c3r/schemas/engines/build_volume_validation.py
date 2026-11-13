from typing import Literal

from pydantic import BaseModel

__all__ = ["BuildVolumeValidation"]


class BuildVolumeValidation(BaseModel):
    fits: bool
    checked: tuple[
        Literal["bed_shape", "max_print_height", "excluded_areas"], ...
    ] = (
        "bed_shape",
        "max_print_height",
    )
    skipped: tuple[
        Literal[
            "geometry",
            "supports",
            "material",
            "arrangement",
            "max_print_height",
        ],
        ...,
    ] = ("geometry", "supports", "material", "arrangement")

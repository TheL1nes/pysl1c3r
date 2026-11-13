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
        Literal["geometry"],
        Literal["supports"],
        Literal["material"],
        Literal["arrangement"],
    ] = ("geometry", "supports", "material", "arrangement")

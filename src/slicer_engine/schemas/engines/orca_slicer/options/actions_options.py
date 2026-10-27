from pathlib import Path
from typing import Literal

from pydantic import DirectoryPath, Field

from slicer_engine.core import BaseOrcaSlicerSchema

__all__ = ["ActionsOptions"]


class ActionsOptions(BaseOrcaSlicerSchema):
    estimate: bool = False
    params_priority_: int = 1

    export_3mf: Path | None = Field(
        default=None, description="Export the project as a 3MF file."
    )

    export_settings: Path | None = Field(
        default=None, description="Export settings to a JSON file."
    )

    export_slicedata: DirectoryPath | None = Field(
        default=None, description="Export slicing data to a directory."
    )

    export_stl: DirectoryPath | None = Field(
        default=None, description="Export objects as a single STL."
    )

    export_stls: DirectoryPath | None = Field(
        default=None,
        description="Export objects as multiple STL files into a directory.",
    )

    info: bool = Field(default=False, description="Output model information.")

    slice: Literal[0] | int | None = Field(
        default=None,
        ge=0,
        description="Slice option: 0 for all plates, or specify a single plate index.",
    )

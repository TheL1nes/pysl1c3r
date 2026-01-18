from typing import Literal

from pydantic import DirectoryPath, Field
from pydantic_extra_types.semantic_version import SemanticVersion

from slicer_engine.core import BaseOrcaSlicerOptions

__all__ = ["OtherOptions"]


class OtherOptions(BaseOrcaSlicerOptions):
    params_priority_: int = 3

    allow_newer_file: bool = Field(
        default=True,
        description="Allow 3mf files created with newer versions to be sliced.",
    )

    avoid_extrusion_cali_region: bool = Field(
        default=False,
        description="If enabled, Arrange will avoid extrusion calibration regions when placing objects.",
    )

    datadir: DirectoryPath = Field(
        ...,
        description=(
            "Load and store settings at the given directory. Useful for maintaining "
            "different profiles or including configurations from network storage."
        ),
    )

    debug: Literal[0, 1, 2, 3, 4, 5] | None = Field(
        default=None,
        description="Debug logging level: 0=fatal, 1=error, 2=warning, 3=info, 4=debug, 5=trace.",
    )

    enable_timelapse: bool = Field(
        default=False,
        description="If enabled, this slicing run will be considered as using timelapse.",
    )

    makerlab_name: str | None = Field(
        default=None, description="MakerLab name used to generate this 3MF."
    )

    makerlab_version: SemanticVersion | None = Field(
        default=None, description="MakerLab version used to generate this 3MF."
    )

    metadata_name: list[str] | None = Field(
        default=None,
        min_length=1,
        description='Metadata name list added into the 3MF, e.g. "name1;name2;...".',
    )

    metadata_value: list[str] | None = Field(
        default=None,
        min_length=1,
        description='Metadata value list added into the 3MF, e.g. "value1;value2;...".',
    )

    skip_modified_gcodes: bool = Field(
        default=False,
        description="Skip modified G-code stored in the 3MF from printer or filament presets.",
    )

    min_save: bool = Field(
        default=True, description="Export 3MF using minimum size."
    )

    mstpp: int | None = Field(
        default=None,
        ge=1,
        description="Maximum slicing time per plate in seconds.",
    )

    mtcpp: int | None = Field(
        default=None,
        ge=1,
        description="Maximum triangle count per plate for slicing.",
    )

    no_check: bool = Field(
        default=False,
        description="Disable validity checks such as G-code path conflict checks.",
    )

    normative_check: bool = Field(
        default=False, description="Enable normative item checking."
    )

    pipe: str | None = Field(
        default=None, description="Send progress updates to the specified pipe."
    )

    uptodate: bool = Field(
        default=False,
        description="Update configuration values in the 3MF to the latest versions.",
    )

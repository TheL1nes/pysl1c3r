from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "ArchiveConversion",
    "ArchiveDiagnostics",
    "ArchiveIssue",
    "ArchiveIssueType",
    "ArchiveMetadata",
    "ArchiveRepair",
    "ArchiveThumbnail",
]


class ArchiveConversion(BaseSlicerResult):
    output_file_path: Path
    layers: int = Field(ge=0)
    changed_layers: int | None = Field(ge=0)
    changed_pixels: int | None = Field(ge=0)
    max_difference: int | None = Field(ge=0, le=255)
    losses: Literal["unknown"]


class ArchiveIssueType(StrEnum):
    ISLAND = "island"
    OVERHANG = "overhang"
    RESIN_TRAP = "resin_trap"
    SUCTION_CUP = "suction_cup"
    TOUCHING_BOUND = "touching_bound"
    PRINT_HEIGHT = "print_height"
    EMPTY_LAYER = "empty_layer"
    DEBUG = "debug"


class ArchiveIssue(BaseSlicerResult):
    type: ArchiveIssueType
    first_layer: int = Field(ge=0)
    last_layer: int = Field(ge=0)
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(ge=0)
    height: int = Field(ge=0)
    pixels: int = Field(ge=0)


class ArchiveDiagnostics(BaseSlicerResult):
    print_height_checked: bool
    issues: list[ArchiveIssue]


class ArchiveMetadata(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    layers: int = Field(ge=0)
    seconds: float = Field(ge=0)
    milliliters: float = Field(ge=0)
    image_volume_ml: float | None = Field(ge=0)
    recalculated_material_ml: float | None = Field(ge=0)
    stored_seconds: float | None = Field(ge=0)
    stored_milliliters: float | None = Field(ge=0)


class ArchiveRepair(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    output_file_path: Path
    layers_before: int = Field(ge=0)
    layers_after: int = Field(ge=0)
    removed_layers: list[Annotated[int, Field(ge=0)]]
    height_before_mm: float = Field(ge=0)
    height_after_mm: float = Field(ge=0)
    seconds_before: float = Field(ge=0)
    seconds_after: float = Field(ge=0)
    other_changes: Literal["unknown"] = "unknown"


class ArchiveThumbnail(BaseSlicerResult):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    data: bytes
    source: Literal["unknown"]
    processing: Literal["uvtools"]
    format: Literal["PNG"]

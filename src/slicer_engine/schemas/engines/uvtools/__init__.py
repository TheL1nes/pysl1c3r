from enum import StrEnum
from typing import Literal

from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "ArchiveDiagnostics",
    "ArchiveIssue",
    "ArchiveIssueType",
    "ArchiveMetadata",
    "ArchiveThumbnail",
]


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


class ArchiveThumbnail(BaseSlicerResult):
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    data: bytes
    source: Literal["unknown"]
    processing: Literal["uvtools"]
    format: Literal["PNG"]

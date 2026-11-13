from typing import Literal

from pydantic import BaseModel, Field

from slicer_engine.core import BaseSlicerResult

__all__ = ["GCodeMove", "GCodeThumbnail"]


class GCodeThumbnail(BaseSlicerResult):
    source: Literal["embedded"] = "embedded"
    format: Literal["PNG", "JPEG", "QOI"]
    width: int = Field(gt=0, le=4096)
    height: int = Field(gt=0, le=4096)
    data: bytes


class GCodeMove(BaseModel):
    layer: int = Field(
        ge=0,
        description="Zero-based layer index from G-code tags; untagged moves use 0.",
    )
    tool: int = Field(ge=0, description="Extruder index from the G-code.")
    kind: Literal["travel", "extrusion"]
    start: tuple[float, float, float]
    end: tuple[float, float, float]

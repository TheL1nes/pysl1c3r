from typing import Literal

from pydantic import BaseModel, Field

__all__ = ["GCodeMove"]


class GCodeMove(BaseModel):
    layer: int = Field(
        ge=0,
        description="Zero-based layer index from G-code tags; untagged moves use 0.",
    )
    tool: int = Field(ge=0, description="Extruder index from the G-code.")
    kind: Literal["travel", "extrusion"]
    start: tuple[float, float, float]
    end: tuple[float, float, float]

from typing import Annotated

from pydantic import Field, FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.gcode import GCodeMove

__all__ = ["read_gcode_moves"]


@validate_call
def read_gcode_moves(
    file: FilePath, *, layer: Annotated[int, Field(ge=0)] | None = None
) -> list[GCodeMove]:
    return [
        GCodeMove(
            layer=move.layer,
            tool=move.tool,
            kind="extrusion" if move.extrusion else "travel",
            start=move.start,
            end=move.end,
        )
        for move in prusa.read_gcode_moves(str(file.resolve()), layer)
    ]

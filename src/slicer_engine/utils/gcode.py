from typing import Annotated

from pydantic import Field, FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa

__all__ = ["render_gcode_layer"]


@validate_call
def render_gcode_layer(
    file: FilePath,
    *,
    layer: Annotated[int, Field(ge=0)],
    width: Annotated[int, Field(ge=32, le=4096)] = 512,
    height: Annotated[int, Field(ge=32, le=4096)] = 512,
) -> bytes:
    return prusa.render_gcode_layer(str(file.resolve()), layer, width, height)

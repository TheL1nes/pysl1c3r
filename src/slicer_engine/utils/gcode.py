from colorsys import hsv_to_rgb
from io import BytesIO
from typing import Annotated

from PIL import Image, ImageDraw
from pydantic import Field, FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.gcode import GCodeMove

__all__ = ["read_gcode_moves", "render_gcode_layer"]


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


@validate_call
def render_gcode_layer(
    file: FilePath,
    *,
    layer: Annotated[int, Field(ge=0)],
    width: Annotated[int, Field(ge=32, le=4096)] = 512,
    height: Annotated[int, Field(ge=32, le=4096)] = 512,
) -> bytes:
    moves = read_gcode_moves(file, layer=layer)
    if not moves:
        raise ValueError("The requested layer has no printable or travel moves")
    extrusion = [move for move in moves if move.kind == "extrusion"]
    bounds_moves = extrusion or moves
    xs = [
        position[0]
        for move in bounds_moves
        for position in (move.start, move.end)
    ]
    ys = [
        position[1]
        for move in bounds_moves
        for position in (move.start, move.end)
    ]
    center_x = (min(xs) + max(xs)) / 2
    center_y = (min(ys) + max(ys)) / 2
    margin = min(width, height) * 0.05
    scale = min(
        (width - 2 * margin) / max(max(xs) - min(xs), 0.001),
        (height - 2 * margin) / max(max(ys) - min(ys), 0.001),
    )
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    for kind in ("travel", "extrusion"):
        for move in moves:
            if move.kind != kind:
                continue
            color = (190, 190, 190)
            if move.kind == "extrusion":
                color = tuple(
                    round(channel * 255)
                    for channel in hsv_to_rgb(
                        (move.tool * 0.618034) % 1, 0.8, 0.8
                    )
                )
            points = [
                (
                    width / 2 + (position[0] - center_x) * scale,
                    height / 2 - (position[1] - center_y) * scale,
                )
                for position in (move.start, move.end)
            ]
            draw.line(points, fill=color, width=2 if kind == "extrusion" else 1)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()

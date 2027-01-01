import re
from collections.abc import Iterator
from contextlib import contextmanager
from io import BytesIO
from math import ceil, sqrt
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from typing import Annotated, Literal
from zipfile import BadZipFile, ZipFile

from PIL import Image, ImageDraw, ImageFont
from pydantic import Field, FilePath, validate_call

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.utils.project_3mf.archive import validate_3mf_archive

__all__ = [
    "GCodeAnalysis",
    "GCodeColorBy",
    "GCodeRole",
    "GCodeView",
    "analyze_gcode",
    "render_gcode_layer",
]

GCodeColorBy = Literal["feature", "tool", "speed", "flow"]
GCodeRole = Literal[
    "model", "support", "interface", "bridge", "unknown", "auxiliary"
]
GCodeView = Literal["top", "isometric", "section"]
Layer = Annotated[int, Field(ge=0, le=4294967295)]


class GCodeAnalysis(BaseSlicerResult):
    toolpath_length_mm: dict[int, dict[str, float]]
    inspection_layers: list[int]
    unavailable: tuple[str, ...] = (
        "unsupported_islands",
        "support_accessibility",
        "bed_contact_area",
        "filament_length_mm",
        "extruded_volume_mm3",
    )

    @property
    def extrusion_mm(self) -> dict[int, dict[str, float]]:
        return self.toolpath_length_mm

    @property
    def critical_layers(self) -> list[int]:
        return self.inspection_layers


@validate_call
def analyze_gcode(
    file: FilePath,
    *,
    plate: Annotated[int, Field(ge=1)] | None = None,
    supports_only: bool = False,
) -> GCodeAnalysis:
    """Summarize straight-line lengths of native moves by layer and role."""
    with gcode_path(file, plate) as path:
        _, _, lengths = prusa.render_gcode_layer(
            str(path), [], 32, 32, "feature", "top", [], False, False
        )
    if not lengths:
        raise ValueError("No extrusion moves in G-code")
    if supports_only:
        lengths = {
            layer: {
                key: mm
                for key, mm in features.items()
                if key in {"Support material", "Support material interface"}
            }
            for layer, features in lengths.items()
        }
        lengths = {
            layer: features for layer, features in lengths.items() if features
        }
    critical = [
        layer
        for layer, features in lengths.items()
        if features.keys()
        & {"Bridge infill", "Support material interface", "Overhang perimeter"}
    ]
    return GCodeAnalysis(toolpath_length_mm=lengths, inspection_layers=critical)


@contextmanager
def gcode_path(file: Path, plate: int | None) -> Iterator[Path]:
    if file.suffix.lower() != THREE_MF_EXTENSION:
        if plate is not None:
            raise ValueError("Plate selection requires a 3MF archive")
        yield file.resolve()
        return
    with TemporaryDirectory() as directory:
        target = Path(directory) / "plate.gcode"
        read_plate(file, plate, target)
        yield target


def read_plate(file: Path, plate: int | None, target: Path) -> None:
    try:
        with ZipFile(file) as archive:
            validate_3mf_archive(archive)
            plates = {
                name
                for name in archive.namelist()
                if re.fullmatch(r"Metadata/plate_[1-9][0-9]*\.gcode", name)
            }
            if not plates:
                raise ValueError("No sliced G-code in this 3MF")
            if plate is None and len(plates) != 1:
                raise ValueError(
                    "Multiple plates in 3MF. Select one with --plate."
                )
            name = (
                next(iter(plates))
                if plate is None
                else f"Metadata/plate_{plate}.gcode"
            )
            if name not in plates:
                raise ValueError(f"No G-code for plate {plate}")
            with archive.open(name) as source, target.open("xb") as output:
                copyfileobj(source, output)
    except BadZipFile as error:
        raise ValueError("Invalid 3MF archive") from error


def add_legend(png: bytes, colors: dict[str, list[int]]) -> bytes:
    font = ImageFont.load_default(size=15)
    cell = 48 + round(max(font.getlength(label) for label in colors))
    with Image.open(BytesIO(png)) as image:
        columns = max(1, image.width // cell)
        rows = (len(colors) + columns - 1) // columns
        width = max(image.width, cell)
        result = Image.new(
            "RGBA", (width, image.height + 24 * rows + 16), "white"
        )
        result.paste(image, ((width - image.width) // 2, 0))
    draw = ImageDraw.Draw(result)
    draw.line((0, image.height, width, image.height), fill="#D6DCE5")
    for index, (label, rgb) in enumerate(colors.items()):
        row, column = divmod(index, columns)
        x, y = 12 + column * cell, image.height + 13 + row * 24
        draw.rounded_rectangle(
            (x, y, x + 13, y + 13), radius=3, fill=tuple(rgb)
        )
        draw.text(
            (x + 21, y + 7), label, font=font, anchor="lm", fill="#182332"
        )
    buffer = BytesIO()
    result.save(buffer, format="PNG")
    return buffer.getvalue()


@validate_call
def render_gcode_layer(
    file: FilePath,
    *,
    layer: Layer | Annotated[list[Layer], Field(min_length=1, max_length=32)],
    view: GCodeView = "top",
    roles: list[GCodeRole] | None = None,
    travel: bool = True,
    overlay: bool = False,
    width: Annotated[int, Field(ge=32, le=4096)] = 512,
    height: Annotated[int, Field(ge=32, le=4096)] = 512,
    plate: Annotated[int, Field(ge=1)] | None = None,
    color_by: GCodeColorBy = "tool",
    legend: bool = False,
) -> bytes:
    """Render a zero-based layer. The optional legend extends the PNG below the plot."""
    layers = [layer] if isinstance(layer, int) else layer
    if len(set(layers)) != len(layers):
        raise ValueError("Layer numbers must be unique")
    with gcode_path(file, plate) as path:
        images, colors, _ = prusa.render_gcode_layer(
            str(path),
            layers,
            width,
            height,
            color_by,
            view,
            list(roles or ()),
            travel,
            overlay,
        )
    png = images[0]
    if len(images) > 1:
        columns = ceil(sqrt(len(images)))
        grid = Image.new(
            "RGB",
            (columns * width, ceil(len(images) / columns) * (height + 22)),
            "white",
        )
        draw = ImageDraw.Draw(grid)
        for index, (number, data) in enumerate(
            zip(layers, images, strict=True)
        ):
            x, y = index % columns * width, index // columns * (height + 22)
            draw.text((x + 4, y + 3), f"Layer {number}", fill="black")
            with Image.open(BytesIO(data)) as tile:
                grid.paste(tile, (x, y + 22))
        buffer = BytesIO()
        grid.save(buffer, format="PNG")
        png = buffer.getvalue()
    return add_legend(png, colors) if legend else png

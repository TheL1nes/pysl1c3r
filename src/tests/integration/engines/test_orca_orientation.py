import math
import re
import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.core import BuildPlateExceededError
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.orca_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

MODELS = Path(__file__).parents[2] / "test_data" / "models"


def first_outer_wall(gcode: str) -> list[tuple[float, float]]:
    lines = gcode.splitlines()
    start = next(
        i
        for i, line in enumerate(lines)
        if line.startswith("; printing object ")
    )
    end = next(
        i
        for i in range(start, len(lines))
        if lines[i].startswith("; stop printing object ")
    )
    points: list[tuple[float, float]] = []
    outer_wall = False
    for line in lines[start:end]:
        if line.startswith((";TYPE:", "; FEATURE:")):
            outer_wall = line in (";TYPE:Outer wall", "; FEATURE: Outer wall")
        if outer_wall and line.startswith("G1 ") and " E" in line:
            x = re.search(r"\bX(-?\d*\.?\d+)", line)
            y = re.search(r"\bY(-?\d*\.?\d+)", line)
            if x and y:
                points.append((float(x.group(1)), float(y.group(1))))
    return points


def bounds(
    points: list[tuple[float, float]],
) -> tuple[float, float, float, float]:
    return (
        min(x for x, _ in points),
        max(x for x, _ in points),
        min(y for _, y in points),
        max(y for _, y in points),
    )


@pytest.mark.native_slicer
def test_orca_auto_orients_before_rotation_and_centering(tmp_path: Path, capfd):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (6, 10, 20))
    )
    engine = OrcaSlicer()
    original = model.read_bytes()
    gcodes = []
    sliced = None
    transforms = [
        TransformOptions(orient=0),
        TransformOptions(orient=1),
        TransformOptions(orient=1, rotate=45),
    ]
    for transform in transforms:
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            transform_options=transform,
        )
        sliced = engine.slice(model, settings=settings)
        gcodes.append(sliced.output_path.read_text())
    estimate = engine.estimate(
        model,
        settings=OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path, transform_options=transforms[-1]
        ),
    )
    assert sliced is not None
    assert estimate.material_g == pytest.approx(
        sliced.estimate.material_g, rel=1e-5
    )
    assert capfd.readouterr().out == ""
    assert model.read_bytes() == original
    layer_counts = [
        int(
            next(
                line.split(": ")[1]
                for line in gcode.splitlines()
                if line.startswith("; total layer number:")
            )
        )
        for gcode in gcodes
    ]
    assert layer_counts == [100, 30, 30]
    base = first_outer_wall(gcodes[1])
    rotated = first_outer_wall(gcodes[2])
    left, right, front, back = bounds(base)
    center_x, center_y = (left + right) / 2, (front + back) / 2
    cos = math.sqrt(0.5)
    expected = [
        (
            center_x + cos * ((x - center_x) - (y - center_y)),
            center_y + cos * ((x - center_x) + (y - center_y)),
        )
        for x, y in base
    ]
    assert bounds(rotated) == pytest.approx(bounds(expected), abs=0.1)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "model",
    [MODELS / "box.step", MODELS / "three_mf" / "prusa-fdm-roundtrip.3mf"],
)
def test_orca_auto_orientation_with_project_and_step(model: Path):
    original = model.read_bytes()
    estimate = OrcaSlicer().estimate(
        model,
        settings=OrcaSlicerBBLSliceSettings(
            transform_options=TransformOptions(orient=1, rotate=45)
        ),
    )
    assert estimate.material_g > 0
    assert model.read_bytes() == original


@pytest.mark.native_slicer
def test_orca_arranges_around_excluded_areas(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    bed: list[tuple[float, float]] = [(0, 0), (40, 0), (40, 40), (0, 40)]
    exclusions: list[tuple[float, float]] = [(0, 0), (20, 0), (20, 40), (0, 40)]
    engine = OrcaSlicer()
    options = PrintOptions(
        printable_area=bed, bed_exclude_area=exclusions, skirt_loops=0
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=options,
        transform_options=TransformOptions(arrange=1),
    )
    result = engine.slice(model, settings=settings)
    points = first_outer_wall(result.output_path.read_text())
    assert points
    assert all(20 < x < 40 for x, _ in points)

    options.bed_exclude_area = bed
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(model, settings=settings)


@pytest.mark.native_slicer
def test_orca_arranges_between_multiple_excluded_areas(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=PrintOptions(
            printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
            bed_exclude_area=[
                (0, 0),
                (10, 0),
                (10, 40),
                (0, 40),
                (30, 0),
                (40, 0),
                (40, 40),
                (30, 40),
            ],
            skirt_loops=0,
        ),
        transform_options=TransformOptions(arrange=1),
    )
    result = OrcaSlicer().slice(model, settings=settings)
    points = first_outer_wall(result.output_path.read_text())
    assert points
    assert all(10 < x < 30 for x, _ in points)

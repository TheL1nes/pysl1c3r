import struct
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.core import BuildPlateExceededError
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options import (
    TransformOptions as OrcaTransforms,
)
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options import (
    TransformOptions as PrusaTransforms,
)
from pysl1c3r.utils.gcode import read_gcode_moves, render_gcode_layer
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_read_gcode_moves(tmp_path: Path):
    file = tmp_path / "model.gcode"
    file.write_text(
        "G90\nM82\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1\n;LAYER_CHANGE\nG1 Z0.4\nG1 X1 Y12 E2\n"
    )
    original = file.read_bytes()
    moves = read_gcode_moves(file)
    extrusion = [move for move in moves if move.kind == "extrusion"]
    assert len(extrusion) == 2
    assert [move.layer for move in extrusion] == [0, 1]
    assert [move.tool for move in extrusion] == [0, 1]
    assert extrusion[0].start == pytest.approx((1, 2, 0.2))
    assert extrusion[0].end == pytest.approx((11, 2, 0.2))
    assert extrusion[1].end == pytest.approx((1, 12, 0.4))
    assert any(move.kind == "travel" for move in moves)
    assert read_gcode_moves(file, layer=1) == [
        move for move in moves if move.layer == 1
    ]
    assert file.read_bytes() == original

    file.write_text("G90\nM82\n")
    assert read_gcode_moves(file) == []


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_read_slicer_gcode(
    engine_type: type[PrusaSlicer] | type[OrcaSlicer], tmp_path: Path
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    engine = engine_type()
    if isinstance(engine, PrusaSlicer):
        output = engine.slice(
            model, settings=PSFDMSliceSettings(output=tmp_path)
        )
    else:
        output = engine.slice(
            model, settings=OrcaSlicerBBLSliceSettings(outputdir=tmp_path)
        )
    moves = read_gcode_moves(output.output_path)
    extrusion = [move for move in moves if move.kind == "extrusion"]
    assert extrusion
    assert len({move.layer for move in extrusion}) > 1
    assert max(move.end[2] for move in extrusion) == pytest.approx(2, abs=0.05)
    assert any(move.kind == "travel" for move in moves)
    image = Image.open(BytesIO(render_gcode_layer(output.output_path, layer=0)))
    assert image.format == "PNG"
    colors = image.getcolors()
    assert colors is not None and len(colors) > 1


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
@pytest.mark.parametrize("arrange", [False, True])
def test_explicit_model_center(
    engine_type: type[PrusaSlicer] | type[OrcaSlicer],
    arrange: bool,
    tmp_path: Path,
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 4, 2))
    )
    engine = engine_type()
    if isinstance(engine, PrusaSlicer):
        transform = PrusaTransforms(rotate=90, center=(36, 24), merge=arrange)
        settings = PSFDMSliceSettings(
            output=tmp_path,
            transform_options=transform,
            options=PrusaOptions(
                start_gcode="",
                end_gcode="",
                binary_gcode=False,
                extruder_offset=[(0, 0)],
                start_filament_gcode=[""],
                end_filament_gcode=[""],
                skirts=0,
                brim_width=0,
            ),
        )
        output = engine.slice(model, settings=settings)
        transform.merge = False
        assert engine.validate_build_volume(model, settings=settings).fits
        transform.center = (-100, -100)
        assert not engine.validate_build_volume(model, settings=settings).fits
        assert not engine.validate_model_configuration(
            model, settings=settings
        ).valid
        with pytest.raises(BuildPlateExceededError):
            engine.estimate(model, settings=settings)
    else:
        transform = OrcaTransforms(
            rotate=90, center=(36, 24), arrange=1 if arrange else 0
        )
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            transform_options=transform,
            options=OrcaOptions(
                machine_start_gcode="",
                machine_end_gcode="",
                extruder_offset=[(0, 0)],
                filament_start_gcode=[""],
                filament_end_gcode=[""],
                skirt_loops=0,
                brim_width=0,
                enable_prime_tower=False,
            ),
        )
        output = engine.slice(model, settings=settings)
        transform.arrange = 0
        assert engine.validate_build_volume(model, settings=settings).fits
        transform.center = (-100, -100)
        assert not engine.validate_build_volume(model, settings=settings).fits
        assert not engine.validate_model_configuration(
            model, settings=settings
        ).valid
        with pytest.raises(BuildPlateExceededError):
            engine.estimate(model, settings=settings)
    moves = read_gcode_moves(output.output_path)
    points = [
        point
        for move in moves
        if move.kind == "extrusion"
        for point in (move.start, move.end)
    ]
    assert points
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    front, back = min(p[1] for p in points), max(p[1] for p in points)
    assert ((left + right) / 2, (front + back) / 2) == pytest.approx(
        (36, 24), abs=0.1
    )
    assert right - left < back - front


@pytest.mark.native_slicer
def test_render_gcode_layer(tmp_path: Path):
    file = tmp_path / "model.gcode"
    file.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1\nG1 X11 Y12 E1\nG1 X1 Y12\n"
    )
    image = Image.open(
        BytesIO(render_gcode_layer(file, layer=0, width=96, height=64))
    )
    assert image.format == "PNG"
    assert image.size == (96, 64)
    colors = image.getcolors()
    assert colors is not None
    assert len(colors) >= 4
    with pytest.raises(ValueError, match="no printable or travel moves"):
        render_gcode_layer(file, layer=2)

    file.write_text("G1 X1 Y2 F1200\n")
    image = Image.open(BytesIO(render_gcode_layer(file, layer=0)))
    assert image.size == (512, 512)

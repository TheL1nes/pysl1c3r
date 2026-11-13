import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.utils.gcode import read_gcode_moves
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

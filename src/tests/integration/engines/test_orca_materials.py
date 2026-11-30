import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.core import NativeSlicerError
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaMaterialAssignment,
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_assigns_materials_to_objects(tmp_path: Path) -> None:
    files = []
    for index in range(2):
        path = tmp_path / f"part-{index}.stl"
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((index * 20, 0, 0), (index * 20 + 10, 10, 5))
        )
        files.append(path)
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate", enable_prime_tower=True
        ),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=1),
            OrcaMaterialAssignment(
                object_index=1, part_index=0, filament_slot=2
            ),
        ],
    )
    engine = OrcaSlicer()
    result = engine.slice(*files, settings=settings)
    assert result.settings.filament_density == pytest.approx([1.24, 1.27])
    gcode = result.output_path.read_text()
    assert {"T0", "T1"} <= set(gcode.splitlines())
    assert "; Z_HEIGHT:" in gcode
    assert settings.material_assignments is not None
    settings.material_assignments[1].filament_slot = 3
    with pytest.raises(NativeSlicerError, match="material assignment"):
        engine.estimate(*files, settings=settings)


@pytest.mark.native_slicer
def test_orca_uses_non_bambu_gcode_for_prusa(tmp_path: Path) -> None:
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    result = engine.slice(
        model, settings=OrcaSlicerPrusaSliceSettings(outputdir=tmp_path)
    )
    assert ";Z:" in result.output_path.read_text()


@pytest.mark.native_slicer
def test_orca_preserves_project_material_assignments(tmp_path: Path) -> None:
    project = (
        Path(__file__).parents[2] / "test_data/models/three_mf/orca-badge.3mf"
    )
    original = project.read_bytes()
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate", enable_prime_tower=True
        ),
    )
    result = OrcaSlicer().slice(project, settings=settings)
    assert {"T0", "T1", "T2", "T3"} <= set(
        result.output_path.read_text().splitlines()
    )
    assert project.read_bytes() == original

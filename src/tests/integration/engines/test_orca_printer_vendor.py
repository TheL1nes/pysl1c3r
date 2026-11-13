import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_identifies_bambu_printer(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    engine = OrcaSlicer()
    for model_name, preset_name, bambu in (
        ("Bambu Lab P1P", "", True),
        ("", "Bambu Lab P1P 0.4 nozzle", True),
        ("Generic printer", "Bambu Lab P1P 0.4 nozzle", False),
    ):
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            options=PrintOptions(
                printer_model=model_name,
                printer_settings_id=preset_name,
                gcode_label_objects=True,
            ),
        )
        result = engine.slice(model, settings=settings)
        gcode = result.output_path.read_text()
        assert ("\nM624 " in gcode) is bambu


@pytest.mark.native_slicer
def test_orca_bambu_uses_two_filaments(tmp_path: Path):
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=PrintOptions(
            printer_model="Bambu Lab P1P",
            enable_support=True,
            support_filament=2,
            support_interface_filament=2,
            filament_diameter=[1.75, 1.75],
            filament_density=[1.24, 1.30],
            filament_colour=["#ff0000", "#0000ff"],
            enable_prime_tower=True,
            skirt_loops=0,
        ),
    )
    result = OrcaSlicer().slice(model, settings=settings)
    commands = set(result.output_path.read_text().splitlines())
    assert {"T0", "T1"} <= commands
    assert result.settings.filament_density == [1.24, 1.30]
    assert result.estimate.support_material_g > 0

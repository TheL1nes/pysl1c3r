import struct
from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_core_one_prusament_pla_matches_orca_reference(tmp_path: Path) -> None:
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    settings = OrcaSlicerPrusaSliceSettings(
        printer="Prusa CORE One 0.4 nozzle",
        process="0.20mm SPEED @CORE One 0.4",
        filaments=["Prusament PLA @CORE One"],
    )
    estimate = engine.estimate(model, settings=settings)
    assert estimate.material_g == pytest.approx(1.0222, abs=0.0001)
    assert estimate.material_ml == pytest.approx(0.824367, abs=0.00001)
    assert estimate.estimated_print_time == pytest.approx(454.26, abs=0.5)

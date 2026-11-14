import json
import struct
from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.core.types.orca_slicer.prusa import (
    OrcaSlicerPrusaPrinterProfileType,
    OrcaSlicerPrusaProcessProfileType,
)
from pysl1c3r.engines.orca_slicer.slice_files import (
    generate_orca_slicer_slice_files,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("printer", "process", "width", "depth", "height", "seconds"),
    [
        (
            "Prusa CORE One 0.4 nozzle",
            "0.20mm SPEED @CORE One 0.4",
            250,
            220,
            270,
            454.26,
        ),
        (
            "Prusa CORE One L 0.4 nozzle",
            "0.20mm SPEED @CORE One L 0.4",
            300,
            300,
            331,
            452.45,
        ),
    ],
)
def test_core_one_prusament_pla_matches_orca_reference(
    tmp_path: Path,
    printer: OrcaSlicerPrusaPrinterProfileType,
    process: OrcaSlicerPrusaProcessProfileType,
    width: int,
    depth: int,
    height: int,
    seconds: float,
) -> None:
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    settings = OrcaSlicerPrusaSliceSettings(
        printer=printer,
        process=process,
        filaments=["Prusament PLA @CORE One"],
        outputdir=tmp_path,
    )
    assert engine.validate_configuration(settings=settings).valid
    estimate = engine.estimate(model, settings=settings)
    assert estimate.material_g == pytest.approx(1.0222, abs=0.0001)
    assert estimate.material_ml == pytest.approx(0.824367, abs=0.00001)
    assert estimate.estimated_print_time == pytest.approx(seconds, abs=0.5)
    result = engine.slice(model, settings=settings)
    assert result.settings.printable_area == [
        (0, 0),
        (width, 0),
        (width, depth),
        (0, depth),
    ]
    assert result.settings.printable_height == height
    assert result.settings.filament_density == [1.24]
    assert result.settings.filament_diameter == [1.75]
    assert result.settings.nozzle_temperature_initial_layer == [230]
    assert result.settings.nozzle_temperature == [225]
    assert result.settings.hot_plate_temp_initial_layer == [60]
    assert result.settings.hot_plate_temp == [60]
    assert result.settings.layer_height == 0.2
    assert result.settings.wall_loops == 2
    assert result.settings.sparse_infill_density == 15
    assert result.settings.sparse_infill_pattern == "crosshatch"


def test_retired_prusa_filament_remains_available() -> None:
    engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    settings = OrcaSlicerPrusaSliceSettings(
        filaments=["Prusa Generic ABS @MK4"]
    )
    with generate_orca_slicer_slice_files(
        engine.slicer.resolve_settings(settings)
    ) as files:
        assert files[2] is not None
        profile = json.loads(files[2].read_text())
    assert profile["filament_density"] == ["1.04"]
    assert profile["filament_flow_ratio"] == ["0.926"]
    assert profile["nozzle_temperature"] == ["260"]
    assert profile["hot_plate_temp"] == ["105"]


@pytest.mark.native_slicer
def test_core_one_l_upstream_defaults_report_incompatible_profiles() -> None:
    engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    settings = OrcaSlicerPrusaSliceSettings(
        printer="Prusa CORE One L 0.6 nozzle",
        process="0.25mm SPEED @CORE One 0.6",
        filaments=["Prusament PLA @CORE One 0.6"],
    )
    result = engine.validate_configuration(settings=settings)
    assert not result.valid
    assert {error.setting for error in result.errors} == {
        "process",
        "filaments[0]",
    }

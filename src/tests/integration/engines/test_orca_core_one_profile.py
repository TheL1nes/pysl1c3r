import json
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import InvalidSlicerSettingsError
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
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.profiles import (
    core_one_prusament_pla,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_sequential_jobs_without_wipe_tower(tmp_path: Path) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    code = """
import sys
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings, OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions

project, model, directory = map(Path, sys.argv[1:])
settings = OrcaSlicerBBLSliceSettings(
    outputdir=directory, plate_id=2, printer="Bambu Lab P1P 0.4 nozzle",
    process="0.20mm Standard @BBL P1P", filaments=["Generic PLA @BBL P1P"] * 4,
    options=PrintOptions(curr_bed_type="Textured PEI Plate", enable_prime_tower=True,
                         wipe_tower_x=[15], wipe_tower_y=[150]),
)
engine = OrcaSlicer()
assert engine.estimate(project, settings=settings).material_g > 0
assert engine.slice(project, settings=settings).estimate.material_g > 0
settings.options.printable_area = [(0, 0), (370.85, 0), (370.85, 284), (0, 284)]
assert engine.estimate(project, settings=settings).material_g > 0
settings = OrcaSlicerPrusaSliceSettings(
    printer="Prusa CORE One MMU3 0.4 nozzle",
    process="0.20mm SOLUBLE FULL @COREONE0.4 + MMU3",
    filaments=["Prusament PLA @CORE One"] * 2,
    options=PrintOptions(support_filament=2, support_interface_filament=2,
                         wipe_tower_x=[190], wipe_tower_y=[150]),
)
engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings(threads=2))
assert engine.estimate(model, settings=settings).material_g > 0
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(project), str(model), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.native_slicer
def test_core_one_soluble_profile_requires_fifth_filament(
    tmp_path: Path,
) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    settings = OrcaSlicerPrusaSliceSettings(
        printer="Prusa CORE One MMU3 0.4 nozzle",
        process="0.20mm SOLUBLE FULL @COREONE0.4 + MMU3",
        filaments=["Prusament PLA @CORE One", "Prusament PLA @CORE One"],
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerPrusaSlicerSettings(threads=2)
    )
    report = engine.validate_configuration(settings=settings)
    assert {error.setting for error in report.errors} >= {
        "support_filament",
        "support_interface_filament",
    }
    with pytest.raises(InvalidSlicerSettingsError, match="support_filament"):
        engine.estimate(model, settings=settings)
    settings.options = PrintOptions(
        support_filament=2,
        support_interface_filament=2,
        wipe_tower_x=[190],
        wipe_tower_y=[150],
    )
    assert engine.validate_configuration(settings=settings).valid


@pytest.mark.native_slicer
def test_core_one_mmu3_assigns_two_materials(tmp_path: Path) -> None:
    files = []
    for index in range(2):
        model = tmp_path / f"box-{index}.stl"
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((index * 20, 0, 0), (index * 20 + 10, 10, 5))
        )
        files.append(model)
    settings = OrcaSlicerPrusaSliceSettings(
        outputdir=tmp_path,
        printer="Prusa CORE One MMU3 0.4 nozzle",
        process="0.20mm SPEED @COREONE0.4 + MMU3",
        filaments=["Prusament PLA @CORE One", "Prusament PLA @CORE One"],
        material_assignments=[
            OrcaMaterialAssignment(object_index=1, filament_slot=2)
        ],
        options=PrintOptions(
            filament_colour=["#FFFFFF", "#000000"],
            flush_volumes_matrix=[0, 100, 100, 0],
            enable_prime_tower=True,
            wipe_tower_x=[190],
            wipe_tower_y=[150],
        ),
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerPrusaSlicerSettings(threads=2)
    )
    assert engine.validate_configuration(settings=settings).valid
    estimate = engine.estimate(*files, settings=settings)
    assert [filament.extruder for filament in estimate.filaments] == [0, 1]
    assert all(filament.model_material_g > 0 for filament in estimate.filaments)
    assert all(
        filament.wipe_tower_material_g > 0 for filament in estimate.filaments
    )
    result = engine.slice(*files, settings=settings)
    assert result.settings.single_extruder_multi_material
    assert {"T0", "T1"} <= set(result.output_path.read_text().splitlines())
    assert result.estimate.material_g == pytest.approx(
        estimate.material_g, rel=1e-5
    )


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
    settings = (
        core_one_prusament_pla()
        if printer == "Prusa CORE One 0.4 nozzle"
        else OrcaSlicerPrusaSliceSettings(
            printer=printer,
            process=process,
            filaments=["Prusament PLA @CORE One"],
        )
    )
    settings.outputdir = tmp_path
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
    if printer == "Prusa CORE One 0.4 nozzle":
        assert result.settings.curr_bed_type == "High Temp Plate"
        assert "M140 S60" in result.output_path.read_text()
        settings.options = None
        default = engine.slice(model, settings=settings)
        assert default.settings.curr_bed_type == "High Temp Plate"
        assert "M140 S60" in default.output_path.read_text()
        settings.options = PrintOptions(curr_bed_type="Cool Plate")
        override = engine.slice(model, settings=settings)
        assert override.settings.curr_bed_type == "Cool Plate"
        assert "M140 S35" in override.output_path.read_text()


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

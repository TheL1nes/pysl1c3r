import json
import re
import struct
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import (
    GCodeTemplateError,
    InvalidSlicerSettingsError,
    SlicingObjectsError,
)
from pysl1c3r.core.types import OrcaSlcierBBLFilamentProfileType
from pysl1c3r.engines.orca_slicer.slicer import filament_slot_errors
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.options import TransformOptions
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    CoolingFanOptions,
    FilamentPropertiesOptions,
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from pysl1c3r.utils.gcode import read_gcode_moves, render_gcode_layer
from pysl1c3r.utils.project_3mf import BAMBU_PROJECT_SETTINGS_PATH
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def test_orca_defers_slot_validation_when_filaments_are_unspecified():
    options = PrintOptions(support_filament=2)
    assert filament_slot_errors(options, 0, None) == []


@pytest.mark.native_slicer
@pytest.mark.parametrize("diameters", [[], [1.75], [1.75, 1.75, 1.75]])
@pytest.mark.parametrize("instance_settings", [False, True])
def test_orca_rejects_filament_diameter_profile_count_mismatch(
    tmp_path: Path, diameters: list[float], instance_settings: bool
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(filament_diameter=diameters),
        outputdir=tmp_path,
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings.model_validate(
            settings.model_dump(exclude_unset=True, exclude={"outputdir"})
        )
        if instance_settings
        else None
    )
    if instance_settings:
        settings = OrcaSlicerBBLSliceSettings(outputdir=tmp_path)
    for report in (
        engine.validate_configuration(settings=settings),
        engine.validate_model_configuration(model, settings=settings),
    ):
        assert not report.valid
        assert any(
            error.setting == "filament_diameter" for error in report.errors
        )
    for operation in (engine.estimate, engine.slice):
        with pytest.raises(
            InvalidSlicerSettingsError, match="filament_diameter"
        ):
            operation(model, settings=settings)


@pytest.mark.native_slicer
def test_orca_checks_mutated_filament_profile_list():
    slicer_settings = OrcaSlicerBBLSlicerSettings()
    slicer_settings.filaments.append("Bambu PLA Basic @BBL X1C")
    engine = OrcaSlicer(slicer_settings=slicer_settings)
    settings = OrcaSlicerBBLSliceSettings(
        options=PrintOptions(filament_diameter=[1.75])
    )
    report = engine.validate_configuration(settings=settings)
    assert any(error.setting == "filament_diameter" for error in report.errors)


@pytest.mark.native_slicer
@pytest.mark.parametrize("mode", ["Manual", "Nozzle Manual"])
@pytest.mark.parametrize(
    "mapping", [None, [], [1], [0, 1], [-1, 1], [1, 1, 1], [1, 2]]
)
def test_orca_rejects_invalid_manual_filament_map(
    tmp_path: Path, mode: str, mapping: list[int] | None
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions.model_validate(
            {"filament_map_mode": mode}
            if mapping is None
            else {"filament_map_mode": mode, "filament_map": mapping}
        ),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=2)
        ],
        outputdir=tmp_path,
    )
    engine = OrcaSlicer()
    for report in (
        engine.validate_configuration(settings=settings),
        engine.validate_model_configuration(model, settings=settings),
    ):
        assert not report.valid
        assert any(error.setting == "filament_map" for error in report.errors)
    for operation in (engine.estimate, engine.slice):
        with pytest.raises(InvalidSlicerSettingsError, match="filament_map"):
            operation(model, settings=settings)


@pytest.mark.native_slicer
def test_orca_manual_filament_map_preserves_second_slot(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(filament_map_mode="Manual", filament_map=[1, 1]),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=2)
        ],
    )
    engine = OrcaSlicer()
    manual = engine.estimate(model, settings=settings)
    assert settings.options is not None
    settings.options.filament_map_mode = "Auto For Flush"
    automatic = engine.estimate(model, settings=settings)
    assert [item.extruder for item in manual.filaments] == [1]
    assert manual.material_g == pytest.approx(automatic.material_g, rel=1e-6)


@pytest.mark.native_slicer
def test_orca_manual_map_accepts_two_nozzles(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab H2D 0.4 nozzle",
        process="0.20mm Standard @BBL H2D",
        filaments=["Bambu PLA Basic @BBL H2D", "Bambu PLA Basic @BBL H2D"],
        options=PrintOptions(filament_map_mode="Manual", filament_map=[1, 2]),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=2)
        ],
    )
    engine = OrcaSlicer()
    assert engine.validate_configuration(settings=settings).valid
    assert [
        item.extruder
        for item in engine.estimate(model, settings=settings).filaments
    ] == [1]
    assert settings.options is not None
    settings.options.nozzle_diameter = [0.4]
    report = engine.validate_configuration(settings=settings)
    assert any(error.setting == "filament_map" for error in report.errors)


@pytest.mark.native_slicer
def test_orca_native_binding_rejects_incomplete_manual_map(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    script = """
import json
import sys
from pysl1c3r.engines.orca_slicer import orca

options = json.dumps({
    "filament_diameter": [1.75, 1.75],
    "filament_colour": ["#ff0000", "#0000ff"],
    "filament_map_mode": "Manual",
    "filament_map": [1],
})
try:
    orca.run([sys.argv[1]], options, [], "{}", "fdm", "", "", 1, True,
             0, 0, False, [orca.MaterialAssignment(0, None, 2)])
except orca.OrcaConfigurationError as error:
    assert "filament_map" in str(error)
else:
    raise AssertionError("Native binding accepted an incomplete map")
assert "filament_map" in orca.validate_orca_configuration(options, [], 0)
try:
    orca.fits_orca_build_volume(sys.argv[1], options, [], 0, "{}", 0)
except orca.OrcaConfigurationError as error:
    assert "filament_map" in str(error)
else:
    raise AssertionError("Build volume validation accepted an incomplete map")
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(model)],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "field",
    [
        "support_filament",
        "support_interface_filament",
        "inner_wall_filament_id",
        "outer_wall_filament_id",
        "bottom_surface_filament_id",
        "top_surface_filament_id",
        "internal_solid_filament_id",
        "sparse_infill_filament_id",
        "wipe_tower_filament",
    ],
)
def test_orca_rejects_unavailable_filament(tmp_path: Path, field: str):
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((126, 126, 0), (130, 130, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions.model_validate({field: 3}),
    )
    engine = OrcaSlicer()
    report = engine.validate_configuration(settings=settings)
    assert not report.valid
    assert any(error.setting == field for error in report.errors)
    for operation in (engine.estimate, engine.slice):
        with pytest.raises(InvalidSlicerSettingsError, match=field):
            operation(model, settings=settings)
    settings.options = PrintOptions.model_validate(
        {field: 2, "filament_diameter": [1.75]}
    )
    report = engine.validate_model_configuration(model, settings=settings)
    assert not report.valid
    assert any(error.setting == field for error in report.errors)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("field", "options"),
    [
        (
            "flush_volumes_matrix",
            PrintOptions(flush_volumes_matrix=[0, -1, 1, 0]),
        ),
        ("flush_multiplier", PrintOptions(flush_multiplier=[-0.1])),
        ("flush_multiplier_fast", PrintOptions(flush_multiplier_fast=[-0.1])),
    ],
)
def test_orca_rejects_negative_purge_values(
    tmp_path: Path, field: str, options: PrintOptions
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P"],
        options=options,
        outputdir=tmp_path,
    )
    engine = OrcaSlicer()
    report = engine.validate_configuration(settings=settings)
    assert not report.valid
    assert any(error.setting == field for error in report.errors)
    report = engine.validate_model_configuration(model, settings=settings)
    assert not report.valid
    assert any(error.setting == field for error in report.errors)
    for operation in (
        engine.validate_build_volume,
        engine.estimate,
        engine.slice,
    ):
        with pytest.raises(InvalidSlicerSettingsError, match=field):
            operation(model, settings=settings)


@pytest.mark.native_slicer
def test_orca_accepts_zero_purge_values(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P"],
        options=PrintOptions(
            flush_volumes_matrix=[0],
            flush_multiplier=[0],
            flush_multiplier_fast=[0],
        ),
    )
    engine = OrcaSlicer()
    assert engine.validate_configuration(settings=settings).valid
    assert engine.estimate(model, settings=settings).material_g > 0


@pytest.mark.native_slicer
@pytest.mark.parametrize("export", [False, True])
def test_orca_validates_purge_matrix(tmp_path: Path, export: bool):
    model = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/bambu-auto-pa-line-dual.3mf"
    )
    options = PrintOptions(
        enable_prime_tower=True,
        wipe_tower_x=[15.0],
        wipe_tower_y=[150.0],
        skirt_loops=0,
        detect_thin_wall=True,
        flush_multiplier=[1.0],
        layer_height=0.1,
        initial_layer_print_height=0.1,
        filament_colour=[
            "#FF0000",
            "#00FF00",
            "#0000FF",
            "#FFFF00",
            "#FF00FF",
            "#00FFFF",
            "#222222",
            "#FFFFFF",
        ],
    )
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 8
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
        plate_id=1,
        options=options,
        outputdir=tmp_path,
    )
    engine = OrcaSlicer()
    for matrix in (None, [0.0, 1.0, 2.0]):
        if matrix is not None:
            options.flush_volumes_matrix = matrix
        with pytest.raises(InvalidSlicerSettingsError, match="matrix"):
            if export:
                engine.slice(model, settings=settings)
            else:
                engine.estimate(model, settings=settings)

    options.flush_volumes_matrix = [
        0 if source == target else 280
        for source in range(8)
        for target in range(8)
    ]
    result = (
        engine.slice(model, settings=settings).estimate
        if export
        else engine.estimate(model, settings=settings)
    )
    assert [filament.extruder for filament in result.filaments] == list(
        range(8)
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize("profiles", [False, True])
def test_orca_uses_selected_filament_flow(tmp_path: Path, profiles: bool):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    options = PrintOptions(
        filament_flow_ratio=[0.5, 1.0],
        filament_diameter=[1.75, 1.75],
        filament_colour=["#ff0000", "#0000ff"],
        curr_bed_type="Textured PEI Plate",
        nozzle_temperature=[230, 230],
        nozzle_temperature_range_low=[190, 190],
        nozzle_temperature_range_high=[260, 260],
    )
    settings = OrcaSlicerBBLSliceSettings(
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=2)
        ],
        options=options,
    )
    if profiles:
        settings.printer = "Bambu Lab P1P 0.4 nozzle"
        settings.process = "0.20mm Standard @BBL P1P"
        settings.filaments = ["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"]
    engine = OrcaSlicer()
    selected = engine.estimate(model, settings=settings)
    options.filament_flow_ratio = [1.0, 1.0]
    same_selected = engine.estimate(model, settings=settings)
    options.filament_flow_ratio = [1.0, 0.5]
    reduced_selected = engine.estimate(model, settings=settings)
    assert selected.model_material_ml is not None
    assert selected.model_material_ml == pytest.approx(
        same_selected.model_material_ml
    )
    assert reduced_selected.model_material_ml == pytest.approx(
        selected.model_material_ml / 2, rel=1e-5
    )
    options.filament_extruder_variant = ["Direct Drive Standard"]
    options.filament_flow_ratio = [0.5, 1.0]
    assert engine.estimate(
        model, settings=settings
    ).model_material_ml == pytest.approx(selected.model_material_ml)
    options.filament_self_index = [1, 3]
    report = engine.validate_configuration(settings=settings)
    assert any(
        error.setting == "filament_self_index" for error in report.errors
    )
    options.filament_self_index = [2, 1]
    options.filament_extruder_variant = [
        "Direct Drive Standard",
        "Direct Drive Standard",
    ]
    options.filament_flow_ratio = [0.5, 1.0]
    custom_mapping = engine.estimate(model, settings=settings)
    assert custom_mapping.model_material_ml == pytest.approx(
        selected.model_material_ml / 2, rel=1e-5
    )


@pytest.mark.native_slicer
def test_orca_maps_single_filament_to_multiple_variants():
    options = PrintOptions(
        filament_diameter=[1.75],
        filament_extruder_variant=[
            "Direct Drive Standard",
            "Direct Drive High Flow",
        ],
    )
    settings = OrcaSlicerBBLSliceSettings(options=options)
    engine = OrcaSlicer()
    report = engine.validate_configuration(settings=settings)
    assert all(
        error.setting != "filament_self_index" for error in report.errors
    )
    options.filament_self_index = [1, 2]
    report = engine.validate_configuration(settings=settings)
    assert any(
        error.setting == "filament_self_index" for error in report.errors
    )


@pytest.mark.native_slicer
def test_orca_maps_filament_flow_to_nozzle_variants(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    options = PrintOptions(
        filament_diameter=[1.75, 1.75],
        filament_colour=["#ff0000", "#0000ff"],
        filament_extruder_variant=[
            "Direct Drive Standard",
            "Direct Drive High Flow",
            "Direct Drive Standard",
            "Direct Drive High Flow",
        ],
        filament_flow_ratio=[0.5, 1.0],
    )
    settings = OrcaSlicerBBLSliceSettings(
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=2)
        ],
        options=options,
    )
    engine = OrcaSlicer()
    report = engine.validate_configuration(settings=settings)
    assert any(
        error.setting == "filament_self_index" for error in report.errors
    )
    with pytest.raises(InvalidSlicerSettingsError, match="filament_self_index"):
        engine.estimate(model, settings=settings)
    with pytest.raises(InvalidSlicerSettingsError, match="filament_self_index"):
        engine.validate_build_volume(model, settings=settings)
    with pytest.raises(InvalidSlicerSettingsError, match="filament_self_index"):
        engine.slice(model, settings=settings)

    options.filament_self_index = [1, 1, 2, 3]
    report = engine.validate_configuration(settings=settings)
    assert any(
        error.setting == "filament_self_index" for error in report.errors
    )

    options.filament_self_index = [1, 1, 2, 2]
    selected = engine.estimate(model, settings=settings)
    options.filament_flow_ratio = [1.0, 1.0]
    unchanged = engine.estimate(model, settings=settings)
    options.filament_flow_ratio = [1.0, 0.5]
    reduced = engine.estimate(model, settings=settings)
    assert selected.model_material_ml is not None
    assert unchanged.model_material_ml == pytest.approx(
        selected.model_material_ml
    )
    assert reduced.model_material_ml == pytest.approx(
        selected.model_material_ml / 2, rel=1e-5
    )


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
        options = PrintOptions(
            printer_model=model_name,
            printer_settings_id=preset_name,
            gcode_label_objects=True,
        )
        if not bambu:
            options.before_layer_change_gcode = "G92 E0"
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            options=options,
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
    moves = read_gcode_moves(result.output_path, layer=0)
    assert {move.tool for move in moves if move.kind == "extrusion"} == {0, 1}
    image = Image.open(BytesIO(render_gcode_layer(result.output_path, layer=0)))
    colors = image.getcolors()
    assert colors is not None
    palette = {color for _, color in colors}
    assert (190, 190, 190) in palette
    assert (
        len(
            {
                color
                for color in palette
                if isinstance(color, tuple) and len(set(color)) > 1
            }
        )
        >= 2
    )
    assert settings.options is not None
    settings.options.flush_volumes_matrix = [0, 111, 222, 0]
    explicit = OrcaSlicer().slice(model, settings=settings)
    assert explicit.settings.flush_volumes_matrix == [0, 111, 222, 0]
    settings.options.flush_volumes_matrix = PrintOptions().flush_volumes_matrix
    with pytest.raises(InvalidSlicerSettingsError, match="matrix"):
        OrcaSlicer().estimate(model, settings=settings)


@pytest.mark.native_slicer
def test_orca_preserves_extruder_printable_area(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    area = [[(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)]]
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=PrintOptions(
            extruder_printable_area=area, extruder_printable_height=[100.0]
        ),
    )
    result = OrcaSlicer().slice(model, settings=settings)
    assert result.settings.extruder_printable_area == area
    assert result.settings.extruder_printable_height == [100.0]


@pytest.mark.native_slicer
@pytest.mark.parametrize("export", [False, True])
def test_orca_reports_gcode_template_errors(tmp_path: Path, export: bool):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=PrintOptions(machine_start_gcode="{missing_slicer_variable}"),
    )
    engine = OrcaSlicer()
    with pytest.raises(GCodeTemplateError) as error:
        if export:
            engine.slice(model, settings=settings)
        else:
            engine.estimate(model, settings=settings)
    assert error.value.detail is not None
    assert "missing_slicer_variable" in error.value.detail
    assert error.value.__cause__ is not None


@pytest.mark.native_slicer
@pytest.mark.parametrize("export", [False, True])
def test_orca_reports_unprintable_object(tmp_path: Path, export: bool):
    model = tmp_path / "box.stl"
    thin = tmp_path / "thin.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 5))
    )
    thin.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (0.1, 10, 10))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path, options=PrintOptions(detect_thin_wall=False)
    )
    engine = OrcaSlicer()
    with pytest.raises(SlicingObjectsError) as error:
        if export:
            engine.slice(model, thin, settings=settings)
        else:
            engine.estimate(model, thin, settings=settings)
    assert error.value.detail is not None
    assert "empty first layer" in error.value.detail
    assert error.value.__cause__ is not None


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("interface_filament", "reference_volumes"),
    [
        (2, [0, 2.1377840, 0, 0]),
        (3, [0, 2.0131470, 0.1185344, 0]),
    ],
)
def test_orca_real_plate_support_material_matches_official_export(
    interface_filament: int, reference_volumes: list[float]
):
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=2,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            enable_support=True,
            support_filament=2,
            support_interface_filament=interface_filament,
            support_threshold_angle=70,
            wipe_tower_x=[15],
            wipe_tower_y=[150],
        ),
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerBBLSlicerSettings(threads=2))
    estimate = engine.estimate(project, settings=settings)
    assert [item.support_material_ml for item in estimate.filaments] == (
        pytest.approx(reference_volumes, abs=0.00001)
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("filaments", "densities", "types"),
    [
        (
            ["Generic PLA @BBL P1P", "Bambu PLA Basic @BBL P1P"],
            [1.24, 1.26],
            ["PLA", "PLA"],
        ),
        (
            ["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
            [1.26, 1.24],
            ["PLA", "PLA"],
        ),
        (
            ["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
            [1.24, 1.27],
            ["PLA", "PETG"],
        ),
    ],
)
def test_orca_uses_each_filament_profile(
    tmp_path: Path,
    filaments: list[OrcaSlcierBBLFilamentProfileType],
    densities: list[float],
    types: list[str],
):
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
        options=PrintOptions(
            enable_support=True,
            support_filament=2,
            support_interface_filament=2,
            enable_prime_tower=True,
            skirt_loops=0,
            wipe_tower_x=[15],
            wipe_tower_y=[150],
            curr_bed_type="Textured PEI Plate",
            nozzle_temperature=[230, 230],
            nozzle_temperature_range_low=[190, 190],
            nozzle_temperature_range_high=[260, 260],
        ),
    )
    engine = OrcaSlicer()
    assert engine.validate_build_volume(model, settings=settings).fits
    estimate = engine.estimate(model, settings=settings)
    result = engine.slice(model, settings=settings)
    assert result.settings.filament_density == pytest.approx(densities)
    assert result.settings.filament_type == types
    assert result.settings.filament_self_index == [1, 2]
    assert {"T0", "T1"} <= set(result.output_path.read_text().splitlines())
    assert result.estimate.material_g == pytest.approx(
        estimate.material_g, rel=1e-5
    )
    assert result.estimate.support_material_g > 0
    assert [item.extruder for item in estimate.filaments] == [0, 1]
    assert sum(item.material_g for item in estimate.filaments) == pytest.approx(
        estimate.material_g
    )
    assert sum(
        item.model_material_g for item in estimate.filaments
    ) == pytest.approx(estimate.model_material_g)
    assert sum(
        item.support_material_g for item in estimate.filaments
    ) == pytest.approx(estimate.support_material_g)
    assert estimate.filaments[0].model_material_g > 0
    assert estimate.filaments[1].support_material_g > 0
    assert sum(item.flush_material_g for item in estimate.filaments) > 0
    assert sum(item.wipe_tower_material_g for item in estimate.filaments) > 0
    for estimated, sliced in zip(
        estimate.filaments, result.estimate.filaments, strict=True
    ):
        assert estimated.flush_material_g == pytest.approx(
            sliced.flush_material_g, rel=1e-5
        )
        assert estimated.wipe_tower_material_g == pytest.approx(
            sliced.wipe_tower_material_g, rel=1e-5
        )
        assert (
            estimated.model_material_g
            + estimated.support_material_g
            + estimated.flush_material_g
            + estimated.wipe_tower_material_g
            <= estimated.material_g + 1e-5
        )
    footer = next(
        line
        for line in result.output_path.read_text().splitlines()
        if line.startswith("; filament used [g] = ")
    )
    actual = [float(value) for value in footer.split("=", 1)[1].split(",")]
    assert [
        item.material_g for item in result.estimate.filaments
    ] == pytest.approx(actual, abs=0.02)
    assert result.model_dump()["estimate"]["filaments"]


@pytest.mark.native_slicer
def test_orca_two_filament_estimate_matches_official_export(tmp_path: Path):
    model = tmp_path / "centered-overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((126, 126, 0), (130, 130, 5))
        + box_triangles((118, 118, 5), (138, 138, 7))
    )
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Bambu PLA Basic @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(
            enable_support=True,
            support_filament=2,
            support_interface_filament=2,
            enable_prime_tower=True,
            skirt_loops=0,
            curr_bed_type="Textured PEI Plate",
            nozzle_temperature=[230, 230],
            nozzle_temperature_range_low=[190, 190],
            nozzle_temperature_range_high=[260, 260],
            independent_support_layer_height=False,
            flush_volumes_matrix=[0, 280, 280, 0],
            filament_long_retractions_when_cut=[False, False],
            filament_retraction_distances_when_cut=[18, 18],
        ),
    )
    estimate = OrcaSlicer().estimate(model, settings=settings)
    assert [item.material_g for item in estimate.filaments] == pytest.approx(
        [3.72, 3.14], abs=0.0051
    )
    assert [item.material_ml for item in estimate.filaments] == pytest.approx(
        [2.95, 2.53], abs=0.0051
    )
    assert estimate.estimated_print_time == pytest.approx(2994, abs=1.01)
    assert [
        item.support_material_ml for item in estimate.filaments
    ] == pytest.approx([0, 0.67142073], abs=0.00001)
    assert [
        item.flush_material_ml for item in estimate.filaments
    ] == pytest.approx([1.25772686, 1.25772686], abs=0.00001)
    settings.filament_options = OrcaSlicerFilamentOptions(
        filament_properties=FilamentPropertiesOptions(
            filament_density=[1.3, 2.0]
        )
    )
    common = OrcaSlicer().estimate(model, settings=settings)
    assert estimate.filaments[0].material_ml is not None
    assert estimate.filaments[1].material_ml is not None
    assert [item.material_g for item in common.filaments] == pytest.approx(
        [
            estimate.filaments[0].material_ml * 1.3,
            estimate.filaments[1].material_ml * 2.0,
        ]
    )
    assert settings.options is not None
    settings.options = PrintOptions.model_validate(
        settings.options.model_dump(
            exclude_unset=True, exclude={"nozzle_temperature"}
        )
    )
    assert settings.filament_options is not None
    settings.filament_options.temperature = TemperatureOptions(
        nozzle_temperature=[210, 245]
    )
    settings.outputdir = tmp_path
    common_slice = OrcaSlicer().slice(model, settings=settings)
    assert common_slice.settings.nozzle_temperature == [210, 245]
    assert re.search(
        r"^M10[49] S245(?:\s|$)",
        common_slice.output_path.read_text(),
        re.MULTILINE,
    )
    settings.filament_options = None
    settings.slot_filament_options = [
        None,
        OrcaSlicerFilamentOptions(
            filament_properties=FilamentPropertiesOptions(
                filament_density=[2.0]
            )
        ),
    ]
    overridden = OrcaSlicer().estimate(model, settings=settings)
    assert overridden.filaments[0].material_g == pytest.approx(
        estimate.filaments[0].material_g
    )
    assert overridden.filaments[1].material_ml == pytest.approx(
        estimate.filaments[1].material_ml
    )
    assert overridden.filaments[1].material_ml is not None
    assert overridden.filaments[1].material_g == pytest.approx(
        overridden.filaments[1].material_ml * 2.0
    )
    assert settings.slot_filament_options is not None
    settings.slot_filament_options[1] = OrcaSlicerFilamentOptions(
        filament_properties=FilamentPropertiesOptions(filament_density=[2, 3])
    )
    with pytest.raises(
        InvalidSlicerSettingsError,
        match="Filament slot 2: filament_density requires exactly one value",
    ):
        OrcaSlicer().estimate(model, settings=settings)
    settings.slot_filament_options[1] = OrcaSlicerFilamentOptions(
        filament_properties=FilamentPropertiesOptions(filament_density=[2])
    )
    assert settings.options is not None
    settings.options.filament_density = [1.24, 1.24]
    with pytest.raises(
        InvalidSlicerSettingsError,
        match="conflict with PrintOptions: filament_density",
    ):
        OrcaSlicer().estimate(model, settings=settings)

    settings.outputdir = tmp_path
    settings.options = PrintOptions(
        enable_support=True,
        support_filament=2,
        support_interface_filament=2,
        enable_prime_tower=True,
        skirt_loops=0,
        curr_bed_type="Textured PEI Plate",
        nozzle_temperature_range_low=[190, 190],
        nozzle_temperature_range_high=[260, 260],
        independent_support_layer_height=False,
        flush_volumes_matrix=[0, 280, 280, 0],
        filament_long_retractions_when_cut=[False, False],
        filament_retraction_distances_when_cut=[18, 18],
    )
    settings.slot_filament_options = [
        None,
        OrcaSlicerFilamentOptions(
            cooling_fan=CoolingFanOptions(fan_max_speed=42),
            temperature=TemperatureOptions(
                nozzle_temperature=[245], nozzle_temperature_initial_layer=[240]
            ),
        ),
    ]
    sliced = OrcaSlicer().slice(model, settings=settings)
    assert sliced.settings.nozzle_temperature == [220, 245]
    assert sliced.settings.nozzle_temperature_initial_layer == [220, 240]
    assert sliced.settings.fan_max_speed == [100, 42]
    assert re.search(
        r"^M10[49] S245(?:\s|$)", sliced.output_path.read_text(), re.MULTILINE
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("plate", "weights", "volumes", "model_volumes", "tower_volumes"),
    [
        (
            1,
            [5.64, 4.81, 2.73, 2.56],
            [4.55, 3.88, 2.20, 2.06],
            [0.8995781, 0.8074496, 0.6087157, 0.5148380],
            [1.4785381, 0.9733825, 0.5451509, 0.4975696],
        ),
        (
            2,
            [4.90, 4.78, 2.65, 4.76],
            [3.95, 3.85, 2.14, 3.84],
            [0.9009314, 0.8065376, 0.6113375, 0.9913037],
            [0.9516257, 0.9516257, 0.4758129, 1.7207326],
        ),
    ],
)
def test_orca_real_plate_materials_match_official_export(
    tmp_path: Path,
    plate: int,
    weights: list[float],
    volumes: list[float],
    model_volumes: list[float],
    tower_volumes: list[float],
):
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=plate,
        # Model centers measured from the official reference exports.
        transform_options=TransformOptions(
            center=(183.964, 113.311) if plate == 1 else (185.425, 142)
        ),
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            flush_multiplier=[0.3],
            wipe_tower_x=[15],
            wipe_tower_y=[150],
        ),
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerBBLSlicerSettings(threads=2))
    estimate = engine.estimate(project, settings=settings)
    assert [item.material_g for item in estimate.filaments] == pytest.approx(
        weights, abs=0.0051
    )
    assert [item.material_ml for item in estimate.filaments] == pytest.approx(
        volumes, abs=0.0051
    )
    assert [
        item.model_material_ml for item in estimate.filaments
    ] == pytest.approx(model_volumes, abs=0.00015)
    assert [
        item.wipe_tower_material_ml for item in estimate.filaments
    ] == pytest.approx(tower_volumes, abs=0.00001)
    assert [
        item.flush_material_ml for item in estimate.filaments
    ] == pytest.approx(
        [2.09621143, 2.09621143, 1.04810571, 1.04810571], abs=0.00001
    )
    result = engine.slice(project, settings=settings)
    assert result.estimate.estimated_print_time == pytest.approx(
        estimate.estimated_print_time, abs=0.01
    )
    match = re.search(
        r"^; model printing time: .*; total estimated time: (.+)$",
        result.output_path.read_text(),
        re.MULTILINE,
    )
    assert match is not None
    seconds = sum(
        int(value) * {"h": 3600, "m": 60, "s": 1}[unit]
        for value, unit in re.findall(r"(\d+)([hms])", match.group(1))
    )
    assert estimate.estimated_print_time == pytest.approx(seconds, abs=1.01)
    assert result.settings.printable_area == [
        (0, 0),
        (256, 0),
        (256, 256),
        (0, 256),
    ]
    reference_time = 6619 if plate == 1 else 6897
    if plate == 2 and sys.platform == "darwin":
        reference_time = 6896
    assert estimate.estimated_print_time == pytest.approx(
        reference_time, abs=1.01
    )


@pytest.mark.native_slicer
def test_orca_uses_project_colors_and_purge_settings(tmp_path: Path):
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 4
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=2,
        transform_options=TransformOptions(center=(185.425, 142)),
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            bottom_color_penetration_layers=0,
            top_color_penetration_layers=0,
            filament_cooling_before_tower=[10] * 4,
            filament_long_retractions_when_cut=[False] * 4,
            filament_retraction_distances_when_cut=[18] * 4,
            filament_retract_length_nc=[10] * 4,
            initial_layer_travel_acceleration=["100%"],
            inner_wall_acceleration=[10000],
            retraction_distances_when_ec=[10] * 4,
            seam_slope_min_length=20,
            seam_slope_start_height=0,
            support_ironing_spacing=0.1,
            wipe_distance=[1],
            wipe_tower_x=[15],
            wipe_tower_y=[150],
        ),
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerBBLSlicerSettings(threads=2))
    estimate = engine.estimate(project, settings=settings)
    assert [item.material_g for item in estimate.filaments] == pytest.approx(
        [9.36, 9.24, 4.88, 6.99], abs=0.0051
    )
    assert [
        item.model_material_ml for item in estimate.filaments
    ] == pytest.approx(
        [0.900931447, 0.806537627, 0.611337506, 0.991303708], abs=0.00015
    )
    assert [
        item.wipe_tower_material_ml for item in estimate.filaments
    ] == pytest.approx(
        [0.951625721, 0.951625721, 0.475812861, 1.720732640], abs=0.00001
    )
    assert [
        item.flush_material_ml for item in estimate.filaments
    ] == pytest.approx(
        [5.696199121, 5.696199121, 2.848099560, 2.848099560], abs=0.00001
    )
    reference_time = 8249 if sys.platform == "darwin" else 8250
    assert estimate.estimated_print_time == pytest.approx(
        reference_time, abs=1.01
    )
    assert estimate.settings.filament_long_retractions_when_cut == [False] * 4
    assert estimate.settings.filament_retraction_distances_when_cut == [18] * 4
    assert estimate.settings.filament_colour == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    assert estimate.settings.flush_multiplier == [1.0]
    assert estimate.settings.flush_volumes_matrix == [
        0 if source == target else 280
        for source in range(4)
        for target in range(4)
    ]
    sliced = engine.slice(project, settings=settings)
    assert sliced.estimate.material_g == pytest.approx(estimate.material_g)
    assert sliced.settings.filament_colour == estimate.settings.filament_colour
    assert engine.validate_model_configuration(project, settings=settings).valid

    assert settings.options is not None
    settings.options.filament_colour = ["#112233"] * 4
    with pytest.raises(InvalidSlicerSettingsError, match="purge matrix"):
        engine.estimate(project, settings=settings)
    report = engine.validate_model_configuration(project, settings=settings)
    assert not report.valid
    assert any("purge matrix" in error.message for error in report.errors)
    settings.options.flush_volumes_matrix = [
        0 if source == target else 140
        for source in range(4)
        for target in range(4)
    ]
    settings.options.flush_multiplier = [0.5]
    overridden = engine.estimate(project, settings=settings)
    assert overridden.settings.filament_colour == ["#112233"] * 4
    assert overridden.settings.flush_volumes_matrix == [
        0 if source == target else 140
        for source in range(4)
        for target in range(4)
    ]
    assert overridden.settings.flush_multiplier == [0.5]
    assert overridden.material_g < estimate.material_g


@pytest.mark.native_slicer
def test_orca_project_purge_matrix_matches_selected_nozzles():
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/bambu-auto-pa-line-dual.3mf"
    )
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Bambu PLA Basic @BBL H2D"
    ] * 8
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab H2D 0.4 nozzle",
        process="0.20mm Standard @BBL H2D",
        filaments=filaments,
        options=PrintOptions(enable_prime_tower=False, skirt_loops=0),
    )
    engine = OrcaSlicer()
    assert engine.validate_model_configuration(project, settings=settings).valid

    settings.printer = "Bambu Lab P1P 0.4 nozzle"
    settings.process = "0.20mm Standard @BBL P1P"
    p1p_filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 8
    settings.filaments = p1p_filaments
    with pytest.raises(InvalidSlicerSettingsError, match="nozzles"):
        engine.estimate(project, settings=settings)
    report = engine.validate_model_configuration(project, settings=settings)
    assert not report.valid
    assert any("nozzles" in error.message for error in report.errors)


@pytest.mark.native_slicer
def test_orca_combines_project_and_mesh_material_settings(tmp_path: Path):
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    mesh = tmp_path / "box.stl"
    mesh.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 2))
    )
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 4
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
        options=PrintOptions(enable_prime_tower=False),
    )
    result = OrcaSlicer().estimate(project, mesh, settings=settings)
    assert result.settings.filament_colour == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    assert result.settings.flush_multiplier == [1.0]
    assert result.settings.flush_volumes_matrix == [
        0 if source == target else 280
        for source in range(4)
        for target in range(4)
    ]


@pytest.mark.native_slicer
@pytest.mark.parametrize("field", ["filament_colour", "flush_multiplier"])
def test_orca_conflicting_project_materials_require_override(
    tmp_path: Path, field: str
):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = tmp_path / "other.3mf"
    with ZipFile(source) as original, ZipFile(project, "w") as modified:
        for member in original.infolist():
            data = original.read(member)
            if member.filename == BAMBU_PROJECT_SETTINGS_PATH:
                config = json.loads(data)
                config[field] = (
                    ["#123456"] * 4 if field == "filament_colour" else ["0.5"]
                )
                data = json.dumps(config).encode()
            modified.writestr(member, data)
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 4
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
    )
    engine = OrcaSlicer()
    with pytest.raises(InvalidSlicerSettingsError, match=field):
        engine.estimate(source, project, settings=settings)
    report = engine.validate_model_configuration(
        source, project, settings=settings
    )
    assert not report.valid
    assert any(field in error.message for error in report.errors)
    settings.options = (
        PrintOptions(
            filament_colour=["#123456"] * 4,
            flush_volumes_matrix=[
                0 if source == target else 280
                for source in range(4)
                for target in range(4)
            ],
        )
        if field == "filament_colour"
        else PrintOptions(flush_multiplier=[0.7])
    )
    options = json.loads(
        engine.slicer.options_configuration(settings, files=(source, project))
    )
    if field == "filament_colour":
        assert options["filament_colour"] == ["#123456"] * 4
    else:
        assert options["flush_multiplier"] == [0.7]


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "problem",
    [
        "negative",
        "missing_matrix",
        "more_colours",
        "nozzles",
        "fast_nozzles",
    ],
)
def test_orca_project_invalid_purge_can_be_overridden(
    tmp_path: Path, problem: str
):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = tmp_path / "invalid-purge.3mf"
    with ZipFile(source) as source_archive, ZipFile(project, "w") as output:
        for member in source_archive.infolist():
            data = source_archive.read(member)
            if member.filename == BAMBU_PROJECT_SETTINGS_PATH:
                config = json.loads(data)
                if problem in {"missing_matrix", "more_colours"}:
                    config.pop("flush_volumes_matrix")
                    if problem == "more_colours":
                        config["filament_colour"] = ["#00793D"]
                else:
                    name, value = {
                        "fast_nozzles": ("flush_multiplier_fast", ["1", "1"]),
                        "nozzles": ("flush_multiplier", ["1", "1"]),
                        "negative": ("flush_multiplier", ["-1"]),
                    }[problem]
                    config[name] = value
                data = json.dumps(config).encode()
            output.writestr(member, data)
    filaments: list[OrcaSlcierBBLFilamentProfileType] = [
        "Generic PLA @BBL P1P"
    ] * 4
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=2,
        transform_options=TransformOptions(center=(185.425, 142)),
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=filaments,
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            wipe_tower_x=[15],
            wipe_tower_y=[150],
        ),
    )
    engine = OrcaSlicer()
    assert settings.options is not None
    if problem == "more_colours":
        settings.options.filament_colour = ["#112233"] * 4
    message = {
        "negative": "flush_multiplier",
        "missing_matrix": "purge matrix",
        "more_colours": "purge matrix",
        "nozzles": "purge multiplier",
        "fast_nozzles": "fast purge multiplier",
    }[problem]
    with pytest.raises(InvalidSlicerSettingsError, match=message):
        engine.estimate(project, settings=settings)
    report = engine.validate_model_configuration(project, settings=settings)
    assert not report.valid
    assert any(message in error.message for error in report.errors)
    if problem in {"missing_matrix", "more_colours"}:
        settings.options.flush_volumes_matrix = [
            0 if source == target else 280
            for source in range(4)
            for target in range(4)
        ]
    elif problem == "fast_nozzles":
        settings.options.flush_multiplier_fast = [1.0]
    else:
        settings.options.flush_multiplier = [1.0]
    assert engine.estimate(project, settings=settings).material_g > 0

import struct
from pathlib import Path
from typing import Literal

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import NativeSlicerError
from pysl1c3r.core.types.orca_slicer.bbl import OrcaSlcierBBLFilamentProfileType
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaMaterialAssignment,
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_selected_printer_uses_its_default_profiles(model: Path) -> None:
    # given
    engine = OrcaSlicer()
    settings = OrcaSlicerBBLSliceSettings(
        printer="Bambu Lab X1 Carbon 0.4 nozzle"
    )

    # when
    result = engine.validate_configuration(model, settings=settings)

    # then
    assert result.errors == []

    # given
    settings.filaments = ["Bambu PLA Basic @BBL X1"]

    # when
    result = engine.validate_configuration(model, settings=settings)

    # then
    assert any("incompatible" in error for error in result.errors)

    # given
    instance_settings = OrcaSlicerBBLSlicerSettings()
    instance_settings.filaments[0] = "Bambu PLA Basic @BBL X1C"
    engine = OrcaSlicer(slicer_settings=instance_settings)
    settings = OrcaSlicerBBLSliceSettings(printer="Bambu Lab X1 0.4 nozzle")

    # when
    result = engine.validate_configuration(model, settings=settings)

    # then
    assert any("incompatible" in error for error in result.errors)


def assert_extrusion_mode(gcode: str, relative: bool, tower: bool) -> None:
    mode = ""
    printing = False
    printing_tower = False
    checked = 0
    checked_tower = 0
    for line in gcode.splitlines():
        command = line.partition(";")[0].strip().split()
        if command and command[0] in {"M82", "M83"}:
            mode = command[0]
        if line.startswith("; printing object "):
            printing = True
        elif line.startswith("; stop printing object "):
            printing = False
        if line.startswith("; CP_TOOLCHANGE_WIPE"):
            printing_tower = True
        elif line.startswith("; WIPE_TOWER_END"):
            printing_tower = False
        if (
            (printing or printing_tower)
            and command
            and command[0] in {"G1", "G2", "G3"}
        ):
            if any(part.startswith("E") for part in command[1:]):
                assert mode == ("M83" if relative else "M82")
                checked += 1
                checked_tower += printing_tower
    assert checked > 0
    if tower:
        assert checked_tower > 0


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("filament", "bed"),
    [
        ("AliZ PA-CF @P1-X1", "Engineering Plate"),
        ("AliZ PETG @P1-X1", "Textured PEI Plate"),
        ("AliZ PETG-CF @P1-X1", "Textured PEI Plate"),
        ("AliZ PETG-Metal @P1-X1", "Textured PEI Plate"),
        ("AliZ PLA @P1-X1", "Textured PEI Plate"),
    ],
)
def test_orca_estimates_aliz_filaments(
    tmp_path: Path,
    filament: OrcaSlcierBBLFilamentProfileType,
    bed: Literal["Engineering Plate", "Textured PEI Plate"],
) -> None:
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        filaments=[filament], options=PrintOptions(curr_bed_type=bed)
    )

    # when
    estimate = OrcaSlicer().estimate(model, settings=settings)

    # then
    assert estimate.material_g > 0
    assert estimate.estimated_print_time > 0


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
        filament_options=OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[230])
        ),
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            wipe_tower_y=[120],
        ),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=1),
            OrcaMaterialAssignment(
                object_index=1, part_index=0, filament_slot=2
            ),
        ],
    )
    engine = OrcaSlicer()
    report = engine.resolve_configuration(*files, settings=settings)
    assert report.requested.nozzle_temperature == [230]
    assert report.effective.nozzle_temperature == [230, 230]
    assert "nozzle_temperature" not in report.conflicts
    estimate = report.estimate
    assert {item.filament_slot for item in estimate.filaments} == {1, 2}
    result = engine.slice(*files, settings=settings)
    assert result.settings.filament_density == pytest.approx([1.24, 1.27])
    assert result.settings.nozzle_temperature == [230, 230]
    assert settings.options is not None
    settings.options.filament_colour = ["#FFFFFF", "#FF99CC"]
    settings.filament_options = OrcaSlicerFilamentOptions(
        temperature=TemperatureOptions(nozzle_temperature=[220, 255])
    )
    per_slot = engine.slice(*files, settings=settings)
    assert per_slot.settings.nozzle_temperature == [220, 255]
    assert per_slot.settings.filament_colour == ["#FFFFFF", "#FF99CC"]
    settings.options.nozzle_temperature = [225, 230]
    assert engine.slice(
        *files, settings=settings
    ).settings.nozzle_temperature == [
        225,
        230,
    ]
    gcode = result.output_path.read_text()
    assert {"T0", "T1"} <= set(gcode.splitlines())
    assert {item.filament_slot for item in result.estimate.filaments} == {1, 2}
    assert sum(
        item.material_g for item in result.estimate.filaments
    ) == pytest.approx(result.estimate.material_g)
    assert all(
        item.purge_material_g is None for item in result.estimate.filaments
    )
    assert "; Z_HEIGHT:" in gcode
    assert settings.material_assignments is not None
    settings.material_assignments[1].filament_slot = 3
    with pytest.raises(NativeSlicerError, match="material assignment"):
        engine.estimate(*files, settings=settings)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("relative", "macro", "tower", "phase"),
    [
        (False, None, False, "change"),
        (False, "M83\nT[next_extruder]\nM82\nG92 E0\n", False, "change"),
        (True, "M82\nT[next_extruder]\n", False, "change"),
        (True, "M82\nT[next_extruder]\nM83\n", False, "change"),
        (True, "M82\nT[next_extruder]\n", True, "change"),
        (True, "M82\nT[next_extruder]\nM83\n", True, "change"),
        (False, "M83\n", False, "start"),
        (True, "M82\n", True, "start"),
        (False, "M83\n", False, "end"),
        (True, "M82\n", True, "end"),
    ],
)
def test_orca_restores_extrusion_mode_after_filament_change(
    tmp_path: Path,
    relative: bool,
    macro: str | None,
    tower: bool,
    phase: Literal["change", "start", "end"],
) -> None:
    # given
    files = []
    for index in range(2):
        path = tmp_path / f"part-{index}.stl"
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((index * 20, 0, 0), (index * 20 + 10, 10, 5))
        )
        files.append(path)
    options = PrintOptions(
        use_relative_e_distances=relative,
        machine_start_gcode="",
        layer_change_gcode="G92 E0" if relative else "",
        enable_prime_tower=tower,
    )
    if macro is not None and phase == "change":
        options.change_filament_gcode = macro
    elif macro is not None:
        options.change_filament_gcode = "T[next_extruder]\n"
        if phase == "start":
            options.filament_start_gcode = [macro, macro]
        else:
            options.filament_end_gcode = [macro, macro]
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=options,
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=1),
            OrcaMaterialAssignment(object_index=1, filament_slot=2),
        ],
    )
    engine = OrcaSlicer()

    # when
    result = engine.slice(*files, settings=settings)
    estimate = engine.estimate(*files, settings=settings)

    # then
    assert_extrusion_mode(result.output_path.read_text(), relative, tower)
    assert result.estimate.material_g < 10
    assert estimate.material_g == pytest.approx(result.estimate.material_g)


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
def test_orca_validates_purge_matrix_for_used_slots(tmp_path: Path) -> None:
    # given
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    second = tmp_path / "second.stl"
    second.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((20, 0, 0), (30, 10, 5))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate", enable_prime_tower=True
        ),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=1),
            OrcaMaterialAssignment(object_index=1, filament_slot=5),
        ],
    )
    engine = OrcaSlicer()
    # when
    with pytest.raises(NativeSlicerError, match="Purge volume matrix"):
        engine.slice(model, second, settings=settings)
    # then
    with pytest.raises(NativeSlicerError, match="Purge volume matrix"):
        engine.estimate(model, second, settings=settings)
    assert any(
        "Purge volume matrix" in error
        for error in engine.validate_configuration(
            model, second, settings=settings
        ).errors
    )
    assert settings.options is not None
    settings.options.flush_volumes_matrix = [0] * 24
    with pytest.raises(NativeSlicerError, match="Purge volume matrix"):
        engine.slice(model, second, settings=settings)
    settings.options.flush_volumes_matrix = [
        0 if i == j else 280 for i in range(5) for j in range(5)
    ]
    result = engine.slice(model, second, settings=settings)
    assert {"T0", "T4"} <= set(result.output_path.read_text().splitlines())


@pytest.mark.native_slicer
def test_orca_preserves_project_material_assignments(tmp_path: Path) -> None:
    # given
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
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            wipe_tower_x=[30],
            wipe_tower_y=[30],
        ),
    )
    # when
    result = OrcaSlicer().slice(project, settings=settings)
    # then
    assert result.settings.printer_settings_id == settings.printer
    assert result.settings.print_settings_id == settings.process
    assert result.settings.filament_settings_id == settings.filaments
    assert result.settings.filament_ids == ["OFDSrzZ8"] * 4
    slots = {"T0", "T1", "T2", "T3"}
    objects: dict[str, set[str]] = {}
    current_slot = ""
    for line in result.output_path.read_text().splitlines():
        if line in slots:
            current_slot = line
        elif line.startswith("; printing object ") and current_slot:
            name = line.removeprefix("; printing object ").split(" id:", 1)[0]
            objects.setdefault(name, set()).add(current_slot)
    # OrcaSlicer 2.5.0 CLI slices this project using all four slots for each object.
    assert objects == {
        "OrcaSlicer Badge Horizontal": slots,
        "OrcaSlicer Badge Vertical": slots,
        "OrcaSlicer Badge Logo": slots,
    }
    settings.plate_id = 1
    selected = OrcaSlicer().estimate(project, settings=settings)
    assert selected.plate is not None and selected.plate.plate_id == 1
    assert {item.filament_slot for item in selected.filaments} == {1, 2, 3, 4}
    assert selected.material_g == pytest.approx(result.estimate.material_g)
    assert project.read_bytes() == original


def test_configuration_evidence(model: Path) -> None:
    # given
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            options=PrintOptions(enable_support=False)
        )
    )
    settings = OrcaSlicerBBLSliceSettings.model_validate(
        {"process_options": {"support": {"enable_support": True}}}
    )
    # when
    report = engine.resolve_configuration(model, settings=settings)
    # then
    assert report.requested.enable_support and report.effective.enable_support
    assert report.estimate.support_material_g == 0
    assert report.sources["enable_support"] == "operation"
    assert report.overridden == ["enable_support"]
    assert report.conflicts == []

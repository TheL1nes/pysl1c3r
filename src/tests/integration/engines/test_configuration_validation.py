import json
import struct
from pathlib import Path
from typing import get_args

import pytest

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from pysl1c3r.core import BuildPlateExceededError
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options import (
    OrcaSlicerFilamentOptions,
    OrcaSlicerProcessOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.fixture
def model(tmp_path: Path) -> Path:
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 8))
    )
    return file


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "engine_type",
    [PrusaSlicer, PrusaSlicerSLA],
)
def test_prusa_configuration(
    model: Path,
    engine_type: type[PrusaSlicer] | type[PrusaSlicerSLA],
) -> None:
    engine = engine_type()
    options = PrusaOptions(max_print_height=5)
    if isinstance(engine, PrusaSlicer):
        report = engine.validate_configuration(
            model,
            settings=PSFDMSliceSettings(output=model.parent, options=options),
        )
    else:
        report = engine.validate_configuration(
            model,
            settings=PSSLASliceSettings(output=model.parent, options=options),
        )
    assert not report.fits and not report.print_checked
    assert any("build volume" in error for error in report.errors)


@pytest.mark.native_slicer
def test_prusa_incompatible_settings(
    model: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_if_sliced() -> None:
        pytest.fail("Configuration validation must not slice")

    monkeypatch.setattr(prusa, "run", fail_if_sliced)
    settings = PSFDMSliceSettings(
        output=model.parent,
        options=PrusaOptions(
            avoid_crossing_perimeters=True, avoid_crossing_curled_overhangs=True
        ),
    )
    report = PrusaSlicer().validate_configuration(model, settings=settings)
    assert report.fits and report.print_checked
    assert any("crossing" in error.lower() for error in report.errors)


@pytest.mark.native_slicer
def test_missing_profile_is_reported(model: Path) -> None:
    engine = PrusaSlicer(
        slicer_settings=PSFDMSlicerSettings(material_profile=None)
    )
    assert (
        "profile_compatibility" in engine.validate_configuration(model).skipped
    )


@pytest.mark.native_slicer
def test_invalid_configuration_skips_model_check(model: Path) -> None:
    settings = PSFDMSliceSettings(
        output=model.parent, options=PrusaOptions(layer_height=0)
    )
    report = PrusaSlicer().validate_configuration(model, settings=settings)
    assert report.errors
    assert not report.model_checked
    assert "build_volume" in report.skipped


@pytest.mark.native_slicer
def test_prusa_incompatible_material_profile(
    model: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = PrusaSlicer()
    directories = tuple(
        tmp_path / name for name in ("printer", "print", "filament")
    )
    for source, target, name in zip(
        engine.slicer.profile_directories,
        directories,
        ("Bambu Lab P1P", "P1P Standard - 0.20mm", "Bambu PLA"),
        strict=True,
    ):
        target.mkdir()
        (target / f"{name}.ini").write_text(
            (source / f"{name}.ini").read_text()
        )
    material = directories[2] / "Bambu PLA.ini"
    material.write_text(
        material.read_text().replace(
            'compatible_printers = "Bambu Lab P1P";"Bambu Lab P1P w Bed Leveling"',
            'compatible_printers = "Another printer"',
        )
    )
    monkeypatch.setattr(engine.slicer, "profile_directories", directories)
    report = engine.validate_configuration(model)
    assert any("Bambu PLA" in error for error in report.errors)
    assert "profile_compatibility" not in report.skipped


@pytest.mark.native_slicer
def test_prusa_sla_material_condition_uses_layer_height(model: Path) -> None:
    settings = PSSLASliceSettings(
        output=model.parent, options=PrusaOptions(layer_height=0.1)
    )
    report = PrusaSlicerSLA().validate_configuration(model, settings=settings)
    assert any("Generic Resin @M7 MAX 0.05" in error for error in report.errors)


@pytest.mark.native_slicer
def test_orca_incompatible_filament_profile(model: Path) -> None:
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    settings = OrcaSlicerBBLSliceSettings(filaments=["Bambu PLA Basic @BBL A1"])
    report = engine.validate_configuration(model, settings=settings)
    assert any("Bambu PLA Basic @BBL A1" in error for error in report.errors)


@pytest.mark.native_slicer
def test_orca_unevaluable_profile_condition_is_reported(tmp_path: Path) -> None:
    profiles = [
        {"type": "machine", "name": "Printer"},
        {
            "type": "process",
            "name": "Process",
            "compatible_printers_condition": "unknown_setting > 0",
        },
        {"type": "filament", "name": "Filament"},
    ]
    paths = []
    for index, profile in enumerate(profiles):
        path = tmp_path / f"{index}.json"
        path.write_text(json.dumps(profile))
        paths.append(str(path))
    result = orca.check_profile_compatibility(
        "{}", paths, "Printer", "Process", ["Filament"]
    )
    assert not result.checked
    assert not result.errors


@pytest.mark.native_slicer
def test_orca_excluded_area(model: Path) -> None:
    options = OrcaOptions(
        printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
        printable_height=30,
        bed_exclude_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
    )
    settings = OrcaSlicerBBLSliceSettings(options=options)
    report = OrcaSlicer().validate_configuration(model, settings=settings)
    assert not report.fits and not report.print_checked
    options.bed_exclude_area = []
    report = OrcaSlicer().validate_configuration(model, settings=settings)
    assert report.fits and report.print_checked


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "name", ["orca-badge.3mf", "bambu-auto-pa-line-dual.3mf"]
)
def test_orca_project_height(name: str) -> None:
    project = Path(__file__).parents[2] / "test_data/models/three_mf" / name
    settings = OrcaSlicerBBLSliceSettings(
        options=OrcaOptions(printable_height=0.1)
    )
    report = OrcaSlicer().validate_configuration(project, settings=settings)
    assert not report.fits


@pytest.mark.native_slicer
def test_dragonfruit_height(model: Path) -> None:
    engine = DragonfruitSlicer()
    estimate = EstimateSettings(build_height_mm=10, object_elevation_mm=5)
    settings = DragonfruitSliceSettings(estimate=estimate)
    report = engine.validate_configuration(model, settings=settings)
    assert not report.fits and "height" not in report.skipped
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(model, settings=settings)
    estimate.build_height_mm = 20
    assert engine.validate_configuration(model, settings=settings).fits
    estimate.build_height_mm = None
    assert (
        "height"
        in engine.validate_configuration(model, settings=settings).skipped
    )


@pytest.mark.native_slicer
def test_native_orca_accepts_option_catalog(model: Path) -> None:
    # given
    options = OrcaOptions(extruder=1, layer_change_gcode="G92 E0").model_dump(
        mode="json", exclude={"params_priority_"}, by_alias=True
    )
    options["wall_infill_order"] = "inner wall/outer wall/infill"
    for group in (OrcaSlicerProcessOptions, OrcaSlicerFilamentOptions):
        for field in group.model_fields.values():
            category = get_args(field.annotation)[0]
            assert category.model_fields.keys() <= options.keys()

    # when
    result = orca.validate_configuration(
        [str(model)], json.dumps(options), [], "{}", "fdm", "", 1, True
    )
    # then
    assert result.print_checked
    assert not result.error


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "name", ["fuzzy_skin_point_dist", "fuzzy_skin_point_distance"]
)
def test_orca_legacy_distance_and_supports(model: Path, name: str) -> None:
    # given
    settings = OrcaSlicerBBLSliceSettings.model_validate(
        {
            "outputdir": model.parent,
            "process_options": {
                "fuzzy_skin": {name: 0.45},
                "support": {
                    "enable_support": True,
                    "support_type": "tree(auto)",
                },
            },
        }
    )
    # when
    result = OrcaSlicer().slice(model, settings=settings)
    # then
    assert result.settings.fuzzy_skin_point_distance == pytest.approx(0.45)
    assert result.settings.enable_support
    assert result.settings.support_type == "tree(auto)"

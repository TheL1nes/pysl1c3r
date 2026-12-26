import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
    Slicer,
)
from pysl1c3r.engines.base import BaseSlicerEngine
from pysl1c3r.schemas.engines.auto import AutoSliceSettings, PrinterProfile
from pysl1c3r.schemas.engines.orca_slicer.estimate import OrcaSliceResult
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate,
    Project3MFPrinter,
)
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import PrusaSliceResult
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf.settings import (
    BAMBU_PROJECT_SETTINGS_PATH,
    PRUSA_PROJECT_SETTINGS_PATH,
)

__all__: list[str] = []

pytestmark = pytest.mark.native_slicer

PROJECTS = Path(__file__).parents[2] / "test_data/models/three_mf"
PRUSA = PROJECTS / "prusa-fdm-roundtrip.3mf"
ORCA = PROJECTS / "orca-badge.3mf"
BAMBU = PROJECTS / "kuwait-multiplate.3mf"
A1 = "Bambu Lab A1 0.4 nozzle"


def copy_with_settings(
    source: Path, target: Path, **changes: str | list[str]
) -> None:
    with ZipFile(source) as archive, ZipFile(target, "w") as copy:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == BAMBU_PROJECT_SETTINGS_PATH:
                data = json.dumps({**json.loads(data), **changes}).encode()
            copy.writestr(entry, data)


@pytest.mark.parametrize(
    ("printer", "backend"),
    [
        ("Bambu Lab P1P", PrusaSlicer),
        ("Anycubic M7 Max", PrusaSlicerSLA),
        ("Prusa CORE One 0.4 nozzle", OrcaSlicer),
        ("photon_mono_m7_max", DragonfruitSlicer),
    ],
)
def test_auto_runs_native_backend(
    printer: PrinterProfile,
    backend: type[
        PrusaSlicer | PrusaSlicerSLA | OrcaSlicer | DragonfruitSlicer
    ],
    model: Path,
    tmp_path: Path,
) -> None:
    # given
    slicer = Slicer(printer=printer)
    settings = AutoSliceSettings(
        output_directory=tmp_path,
        layer_height_mm=0.05 if slicer.technology == "sla" else 0.15,
        supports=backend is PrusaSlicerSLA,
    )

    # when
    selected = slicer.select((model,), settings)
    estimate = slicer.estimate(model, settings=settings)
    result = slicer.slice(model, settings=settings)

    # then
    assert isinstance(slicer, BaseSlicerEngine)
    assert isinstance(selected, backend)
    assert result.output_path.parent == tmp_path
    assert result.output_path.stat().st_size > 0
    assert result.estimate.material_g == pytest.approx(
        estimate.material_g, rel=0.01
    )
    assert estimate.estimated_print_time > 0


def test_prusa_project_preserves_settings_across_jobs(tmp_path: Path) -> None:
    # given
    slicer = Slicer()
    job = AutoSliceSettings(
        output_directory=tmp_path, perimeters=3, infill_density_percent=0
    )

    # when
    changed = slicer.slice(PRUSA, settings=job)
    original = slicer.slice(
        PRUSA, settings=AutoSliceSettings(output_directory=tmp_path)
    )

    # then
    assert isinstance(changed, PrusaSliceResult)
    assert isinstance(original, PrusaSliceResult)
    assert (
        original.settings.layer_height == changed.settings.layer_height == 0.15
    )
    assert (
        original.settings.printer_settings_id
        == changed.settings.printer_settings_id
    )
    assert original.settings.perimeters == 2
    assert original.settings.fill_density == 15
    assert changed.settings.perimeters == 3
    assert changed.settings.fill_density == 0


@pytest.mark.parametrize("saved", [[], ["Custom PETG"]])
def test_orca_project_preserves_settings_without_printer(
    tmp_path: Path, saved: list[str]
) -> None:
    # given
    slicer = Slicer(printer=A1)
    job = AutoSliceSettings(layer_height_mm=0.24, output_directory=tmp_path)
    project = tmp_path / "badge.3mf"
    copy_with_settings(
        ORCA,
        project,
        wall_loops="5",
        sparse_infill_density="33%",
        filament_settings_id=saved,
    )

    # when
    with pytest.raises(ValueError, match="supported printer"):
        Slicer().estimate(ORCA)
    estimate = slicer.estimate(ORCA)
    result = slicer.slice(project, settings=job)

    # then
    assert estimate.material_g > 0
    assert isinstance(result, OrcaSliceResult)
    assert result.settings.printer_settings_id == A1
    assert result.settings.filament_settings_id == (
        saved or ["Bambu PLA Basic @BBL A1"]
    )
    assert result.settings.layer_height == 0.24
    assert result.settings.wall_loops == 5
    assert result.settings.sparse_infill_density == 33


def test_bambu_plate_preserves_printer_and_filaments(tmp_path: Path) -> None:
    # given
    slicer = Slicer()
    job = AutoSliceSettings(plate_id=1, output_directory=tmp_path)
    corrected = tmp_path / "plate.3mf"
    copy_with_settings(BAMBU, corrected, raft_first_layer_expansion="0")

    # when
    validation = slicer.validate_configuration(BAMBU, settings=job)
    assert any(
        "raft_first_layer_expansion" in error for error in validation.errors
    )
    with pytest.raises(ValueError, match="raft_first_layer_expansion"):
        slicer.estimate(BAMBU, settings=job)
    original = slicer.slice(corrected, settings=job)
    overrides = AutoSliceSettings(
        plate_id=1,
        perimeters=3,
        supports=True,
        infill_density_percent=27,
        output_directory=tmp_path,
    )
    changed = Slicer(printer=A1).slice(corrected, settings=overrides)

    # then
    assert isinstance(original, OrcaSliceResult)
    assert isinstance(changed, OrcaSliceResult)
    assert changed.estimate.plate and changed.estimate.plate.plate_id == 1
    assert (
        len(original.estimate.filaments) == len(changed.estimate.filaments) == 4
    )
    assert (
        original.settings.filament_settings_id
        == changed.settings.filament_settings_id
    )
    assert len(original.settings.filament_settings_id) == 4
    assert (
        original.settings.printer_settings_id
        == changed.settings.printer_settings_id
        == A1
    )
    assert (
        original.settings.layer_height == changed.settings.layer_height == 0.2
    )
    assert original.settings.wall_loops == 2
    assert original.settings.sparse_infill_density == 15
    assert not original.settings.enable_support
    assert changed.settings.wall_loops == 3
    assert changed.settings.sparse_infill_density == 27
    assert changed.settings.enable_support


@pytest.mark.parametrize("printer", ["Bambu Lab P1P", A1])
def test_auto_roundtrip(
    printer: PrinterProfile,
    model: Path,
    project: Project3MFCreate,
    tmp_path: Path,
) -> None:
    # given
    slicer = Slicer(printer=printer)
    output = tmp_path / "project.3mf"
    raw = tmp_path / "mesh.3mf"

    # when
    slicer.create_project(project, output_file_path=output)
    slicer.export_project(model, output_file_path=raw)
    settings = AutoSliceSettings(
        material_profile="Bambu PLA" if printer == "Bambu Lab P1P" else None,
        output_directory=tmp_path,
    )
    result = Slicer().slice(output, settings=settings)

    # then
    assert project.printer is None
    assert inspect_3mf_structure(output).printers[0].profile == printer
    assert slicer.info(raw)[0].file_path == raw
    assert result.estimate.material_g > 0
    if printer == A1:
        assert isinstance(result, OrcaSliceResult)
        assert result.settings.printer_model == "Bambu Lab A1"


def test_auto_requires_compatible_profiles(model: Path, tmp_path: Path) -> None:
    # given
    mini = Slicer(printer="Prusa MINI 0.4 nozzle")
    core = Slicer(printer="Prusa CORE One 0.4 nozzle")
    settings = AutoSliceSettings(
        process_profile="0.20mm Standard @MK4", output_directory=tmp_path
    )

    # when / then
    assert mini.info(model)[0].file_path == model
    with pytest.raises(ValueError, match="supported material"):
        mini.estimate(model)
    with pytest.raises(ValueError, match="incompatible"):
        core.slice(model, settings=settings)
    assert not list(tmp_path.glob("*.gcode"))
    material = AutoSliceSettings(material_profile="Prusa Generic PLA")
    assert mini.estimate(model, settings=material).material_g > 0


@pytest.mark.parametrize(
    "job",
    [
        AutoSliceSettings(process_profile="0.20mm Standard @BBL P1P"),
        AutoSliceSettings(material_profile="Bambu PLA Basic @BBL X1C"),
    ],
)
def test_auto_checks_explicit_profiles_for_3mf(job: AutoSliceSettings) -> None:
    # given
    slicer = Slicer(printer=A1)

    # when / then
    with pytest.raises(ValueError, match="incompatible"):
        slicer.estimate(ORCA, settings=job)


def test_auto_estimates_with_embedded_catalog_printer(tmp_path: Path) -> None:
    # given
    project = tmp_path / "badge.3mf"
    copy_with_settings(
        ORCA,
        project,
        printer_settings_id="Bambu Lab H2C 0.4 nozzle",
        printer_model="Bambu Lab H2C",
    )

    # when
    estimate = Slicer().estimate(project)

    # then
    assert estimate.material_g > 0
    with pytest.raises(ValueError, match="Unsupported project printer"):
        copy_with_settings(
            ORCA, project, printer_settings_id="Unknown 0.4 nozzle"
        )
        Slicer().select((project,))


def test_auto_rejects_mismatched_machine(tmp_path: Path) -> None:
    # given
    project = tmp_path / "conflict.3mf"
    copy_with_settings(
        ORCA, project, printer_settings_id=A1, printer_model="Bambu Lab P1P"
    )

    # when / then
    with pytest.raises(ValueError, match="printer model"):
        Slicer().select((project,))


def test_auto_rejects_conflicts_before_slicing(
    project: Project3MFCreate, tmp_path: Path
) -> None:
    # given
    slicer = Slicer()
    resin = Slicer(printer="sonic_mega_8k_v2")

    # when / then
    with pytest.raises(ValueError, match="requires SLA"):
        Slicer(printer="Anycubic M7 Max", technology="fdm")
    with pytest.raises(ValueError, match="technology conflicts"):
        Slicer(technology="sla").estimate(BAMBU)
    with pytest.raises(ValueError, match="printer conflicts"):
        Slicer(printer="Bambu Lab P1P").estimate(BAMBU)
    with pytest.raises(ValueError, match="conflicting slicer settings"):
        slicer.info(PRUSA, BAMBU)
    with pytest.raises(ValueError, match="conflicting printer profiles"):
        slicer.info(ORCA, BAMBU)
    assert slicer.info(PROJECTS / "bambu-auto-pa-line-dual.3mf")
    with pytest.raises(ValueError, match="creation is not supported"):
        resin.create_project(project, output_file_path=tmp_path / "resin.3mf")
    project.plates[0].objects[0].parts[0].file_path = BAMBU
    project.printer = Project3MFPrinter(profile="Bambu Lab P1P")
    with pytest.raises(ValueError, match="conflicting printer profiles"):
        slicer.create_project(
            project, output_file_path=tmp_path / "conflict.3mf"
        )
    with pytest.raises(ValidationError, match="supports_typo"):
        AutoSliceSettings.model_validate({"supports_typo": True})


@pytest.mark.parametrize(
    ("settings", "error"),
    [
        (AutoSliceSettings(infill_density_percent=0), "only supported for FDM"),
        (AutoSliceSettings(plate_id=1), "Plate selection"),
        (AutoSliceSettings(material_profile="Bambu PLA"), "Profiles"),
    ],
)
def test_auto_rejects_invalid_sla_options(
    model: Path, settings: AutoSliceSettings, error: str
) -> None:
    # given
    slicer = Slicer(printer="photon_mono_m7_max")

    # when / then
    with pytest.raises(ValueError, match=error):
        slicer.estimate(model, settings=settings)


def test_prusa_metadata_and_printer_fallback(tmp_path: Path) -> None:
    # given
    project = tmp_path / "settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            PRUSA_PROJECT_SETTINGS_PATH, "; printer_technology = SLA\n"
        )

    # when
    slicer = Slicer(printer="Anycubic M7 Max")
    engine = slicer.select((project,))

    # then
    assert isinstance(engine, PrusaSlicerSLA)
    assert engine.slicer_settings.printer_profile == "Anycubic M7 Max"
    assert engine.slicer_settings.material_profile is None
    with pytest.raises(ValueError, match="technology conflicts"):
        Slicer(printer="Bambu Lab P1P").select((project,))


@pytest.mark.parametrize(
    ("metadata", "error"),
    [
        ("; nozzle_diameter = 0.4", "Cannot verify"),
        ("; printer_model = unknown", "Cannot determine"),
        ("; printer_model = unknown\n; printer_technology = FFF", "incomplete"),
        (
            "; printer_settings_id = Bambu Lab P1P\n; printer_technology = SLA",
            "technology conflicts",
        ),
    ],
)
def test_auto_rejects_incomplete_prusa_project(
    tmp_path: Path, metadata: str, error: str
) -> None:
    # given
    project = tmp_path / "settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(PRUSA_PROJECT_SETTINGS_PATH, metadata)

    # when / then
    with pytest.raises(ValueError, match=error):
        Slicer().select((project,))

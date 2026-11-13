import struct
from math import hypot
from pathlib import Path
from typing import Literal
from unittest.mock import Mock
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.core import (
    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
    PATH_TO_PRUSA_SLICER_SLA_DATADIR,
)
from slicer_engine.engines.prusa_slicer import (
    PlateArrangementUnsupportedError,
    PlateNotFoundError,
    prusa,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.options import TransformOptions
from slicer_engine.schemas.engines.prusa_slicer.plate_result import (
    PrusaPlateEstimate,
    PrusaPlateSliceResult,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRUSA_PROJECT = (
    Path(__file__).parents[2]
    / "test_data"
    / "models"
    / "three_mf"
    / "prusa-fdm-roundtrip.3mf"
)


def create_shared_project(project: Path, shared: Path) -> None:
    with ZipFile(project) as archive, ZipFile(shared, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                build = root.find(f"{{{CORE}}}build")
                assert build is not None
                build[1].set("objectid", build[0].attrib["objectid"])
                resources = root.find(f"{{{CORE}}}resources")
                assert resources is not None
                resources.remove(resources[1])
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            elif entry.filename == "Metadata/Slic3r_PE_model.config":
                root = ElementTree.fromstring(data)
                root.remove(root[1])
                root[0].set("instances_count", "2")
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            output.writestr(entry, data)


def place_on_prusa_plates(
    source: Path, project: Path, printer: Path, *, legacy: bool
) -> None:
    shape = next(
        line.split(" = ", 1)[1]
        for line in printer.read_text().splitlines()
        if line.startswith("bed_shape = ")
    )
    points = [tuple(map(float, point.split("x"))) for point in shape.split(",")]
    min_x, max_x = min(p[0] for p in points), max(p[0] for p in points)
    min_y, max_y = min(p[1] for p in points), max(p[1] for p in points)
    width, height = max_x - min_x, max_y - min_y
    gap = width * 0.2 if legacy else min(100, hypot(width, height) * 0.3)
    ElementTree.register_namespace("", CORE)
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                if legacy:
                    for metadata in root.findall(f"{{{CORE}}}metadata"):
                        if metadata.get("name") == "Application":
                            metadata.text = "PrusaSlicer-2.8.0"
                build = root.find(f"{{{CORE}}}build")
                assert build is not None
                for index, item in enumerate(build):
                    x = min_x + width / 2 + index * (width + gap)
                    y = min_y + height / 2
                    item.set("transform", f"1 0 0 0 1 0 0 0 1 {x} {y} 0")
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            output.writestr(entry, data)


@pytest.mark.native_slicer
@pytest.mark.parametrize("technology", ["fdm", "sla"])
@pytest.mark.parametrize("legacy", [False, True])
def test_prusa_plate_objects_without_slicing(
    tmp_path: Path,
    technology: Literal["fdm", "sla"],
    legacy: bool,
    monkeypatch: pytest.MonkeyPatch,
):
    models = [tmp_path / "first.stl", tmp_path / "second.stl"]
    for model in models:
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (8, 8, 5))
        )
    engine = PrusaSlicer() if technology == "fdm" else PrusaSlicerSLA()
    printer_directory = (
        PATH_TO_PRUSA_SLICER_FDM_DATADIR
        if technology == "fdm"
        else PATH_TO_PRUSA_SLICER_SLA_DATADIR
    )
    printer = (
        printer_directory
        / "printer"
        / (
            "Bambu Lab P1P.ini"
            if technology == "fdm"
            else "Anycubic M7 Max.ini"
        )
    )
    source = engine.export_project(
        *models, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "plates.3mf"
    place_on_prusa_plates(source, project, printer, legacy=legacy)
    original = project.read_bytes()
    monkeypatch.setattr(
        prusa, "run", Mock(side_effect=AssertionError("Unexpected slice"))
    )
    for index, model in enumerate(models, 1):
        objects = engine.plate_objects(project, plate_id=index)
        assert len(objects) == 1
        assert objects[0].name == model.name
        assert objects[0].instance_count == 1
    shared = tmp_path / "shared.3mf"
    create_shared_project(project, shared)
    for plate_id in (1, 2):
        objects = engine.plate_objects(shared, plate_id=plate_id)
        assert [(item.name, item.instance_count) for item in objects] == [
            (models[0].name, 1)
        ]
    with pytest.raises(PlateNotFoundError):
        engine.plate_objects(project, plate_id=3)
    with pytest.raises(ValidationError):
        engine.plate_objects(project, plate_id=0)
    with pytest.raises(ValidationError):
        engine.plate_objects(tmp_path / "missing.3mf", plate_id=1)
    with pytest.raises(ValueError, match="3MF project"):
        engine.plate_objects(models[0], plate_id=1)
    small_bed = PrintOptions(bed_shape=[(0, 0), (4, 0), (4, 4), (0, 4)])
    with pytest.raises(PlateNotFoundError):
        if isinstance(engine, PrusaSlicer):
            engine.plate_objects(
                project,
                plate_id=1,
                settings=PSFDMSliceSettings(output=tmp_path, options=small_bed),
            )
        else:
            engine.plate_objects(
                project,
                plate_id=1,
                settings=PSSLASliceSettings(output=tmp_path, options=small_bed),
            )
    assert project.read_bytes() == original


@pytest.mark.native_slicer
@pytest.mark.parametrize("technology", ["fdm", "sla"])
@pytest.mark.parametrize("legacy", [False, True])
def test_prusa_selected_plate(
    tmp_path: Path, technology: Literal["fdm", "sla"], legacy: bool
):
    small, large = (tmp_path / "small.stl", tmp_path / "large.stl")
    for path, size in ((small, 5), (large, 8)):
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (size, size, 5))
        )
    if technology == "fdm":
        engine = PrusaSlicer()
        printer = (
            PATH_TO_PRUSA_SLICER_FDM_DATADIR / "printer" / "Bambu Lab P1P.ini"
        )
    else:
        engine = PrusaSlicerSLA()
        printer = (
            PATH_TO_PRUSA_SLICER_SLA_DATADIR / "printer" / "Anycubic M7 Max.ini"
        )
    source = engine.export_project(
        small, large, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "plates.3mf"
    place_on_prusa_plates(source, project, printer, legacy=legacy)
    original = project.read_bytes()
    for plate_id, model in ((1, small), (2, large)):
        if technology == "fdm":
            volume_settings = PSFDMSliceSettings(
                output=tmp_path,
                plate_id=plate_id,
                options=PrintOptions(max_print_height=150),
                transform_options=TransformOptions(scale=25, rotate_x=90),
            )
            fits = PrusaSlicer().validate_build_volume(
                project, settings=volume_settings
            )
            settings = PSFDMSliceSettings(output=tmp_path, plate_id=plate_id)
            assert (
                PrusaSlicer()
                .validate_model_configuration(project, settings=settings)
                .valid
            )
            estimate = PrusaSlicer().estimate(project, settings=settings)
            result = PrusaSlicer().slice(project, settings=settings)
        else:
            volume_settings_sla = PSSLASliceSettings(
                output=tmp_path,
                plate_id=plate_id,
                options=PrintOptions(max_print_height=150),
                transform_options=TransformOptions(scale=25, rotate_x=90),
            )
            fits = PrusaSlicerSLA().validate_build_volume(
                project, settings=volume_settings_sla
            )
            settings_sla = PSSLASliceSettings(
                output=tmp_path, plate_id=plate_id
            )
            assert (
                PrusaSlicerSLA()
                .validate_model_configuration(project, settings=settings_sla)
                .valid
            )
            estimate = PrusaSlicerSLA().estimate(project, settings=settings_sla)
            result = PrusaSlicerSLA().slice(project, settings=settings_sla)
        assert fits.fits is (plate_id == 1)
        expected = engine.estimate(model)
        assert isinstance(estimate, PrusaPlateEstimate)
        assert estimate.plate_id == plate_id
        assert estimate.model_material_ml == pytest.approx(
            expected.model_material_ml
        )
        assert isinstance(result, PrusaPlateSliceResult)
        assert result.plate_id == plate_id
        assert result.estimate.model_material_ml == pytest.approx(
            estimate.model_material_ml
        )
        assert result.output_path.is_file()
    assert project.read_bytes() == original
    shared = tmp_path / "shared.3mf"
    create_shared_project(project, shared)
    expected = engine.estimate(small)
    for plate_id in (1, 2):
        if technology == "fdm":
            assert (
                PrusaSlicer()
                .validate_build_volume(
                    shared,
                    settings=PSFDMSliceSettings(
                        output=tmp_path, plate_id=plate_id
                    ),
                )
                .fits
            )
            selected = PrusaSlicer().estimate(
                shared,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=plate_id),
            )
        else:
            assert (
                PrusaSlicerSLA()
                .validate_build_volume(
                    shared,
                    settings=PSSLASliceSettings(
                        output=tmp_path, plate_id=plate_id
                    ),
                )
                .fits
            )
            selected = PrusaSlicerSLA().estimate(
                shared,
                settings=PSSLASliceSettings(output=tmp_path, plate_id=plate_id),
            )
        assert selected.model_material_ml == pytest.approx(
            expected.model_material_ml
        )
    if technology == "fdm":
        default_estimate = PrusaSlicer(
            slicer_settings=PSFDMSlicerSettings(plate_id=1)
        ).estimate(project)
        with pytest.raises(PlateArrangementUnsupportedError):
            PrusaSlicer().estimate(
                project,
                settings=PSFDMSliceSettings(
                    output=tmp_path,
                    plate_id=1,
                    transform_options=TransformOptions(merge=True),
                ),
            )
        with pytest.raises(PlateNotFoundError):
            PrusaSlicer().estimate(
                project,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=3),
            )
        with pytest.raises(PlateNotFoundError):
            PrusaSlicer().validate_build_volume(
                project,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=3),
            )
    else:
        default_estimate = PrusaSlicerSLA(
            slicer_settings=PSSLASlicerSettings(plate_id=1)
        ).estimate(project)
        with pytest.raises(PlateNotFoundError):
            PrusaSlicerSLA().estimate(
                project,
                settings=PSSLASliceSettings(output=tmp_path, plate_id=3),
            )
        with pytest.raises(PlateNotFoundError):
            PrusaSlicerSLA().validate_build_volume(
                project,
                settings=PSSLASliceSettings(output=tmp_path, plate_id=3),
            )
        with pytest.raises(PlateArrangementUnsupportedError):
            PrusaSlicerSLA().estimate(
                project,
                settings=PSSLASliceSettings(
                    output=tmp_path,
                    plate_id=1,
                    transform_options=TransformOptions(merge=True),
                ),
            )
    assert isinstance(default_estimate, PrusaPlateEstimate)
    assert default_estimate.plate_id == 1


@pytest.mark.native_slicer
def test_prusa_plate_on_real_project(tmp_path: Path):
    engine = PrusaSlicer()
    options = PrintOptions(bed_shape=[(0, 0), (360, 0), (360, 360), (0, 360)])
    whole = engine.estimate(
        PRUSA_PROJECT,
        settings=PSFDMSliceSettings(output=tmp_path, options=options),
    )
    selected = engine.estimate(
        PRUSA_PROJECT,
        settings=PSFDMSliceSettings(
            output=tmp_path, plate_id=1, options=options
        ),
    )
    assert isinstance(selected, PrusaPlateEstimate)
    assert selected.plate_id == 1
    assert selected.model_material_ml == pytest.approx(
        whole.model_material_ml, rel=1e-4
    )

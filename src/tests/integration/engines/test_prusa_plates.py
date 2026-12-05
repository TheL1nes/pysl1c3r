import struct
from math import hypot
from pathlib import Path
from typing import Literal
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.core import (
    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
    PATH_TO_PRUSA_SLICER_SLA_DATADIR,
)
from slicer_engine.core.exceptions.prusa_slicer import (
    PlateOperationUnsupportedError,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def shared_project(project: Path, output_path: Path) -> None:
    namespace = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    with ZipFile(project) as archive, ZipFile(output_path, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                build = root.find(f"{{{namespace}}}build")
                resources = root.find(f"{{{namespace}}}resources")
                assert build is not None and resources is not None
                build[1].set("objectid", build[0].attrib["objectid"])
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


def verify_shared_plates(
    project: Path,
    model: Path,
    technology: Literal["fdm", "sla"],
    tmp_path: Path,
) -> None:
    # Copies of one object can be placed on different plates.
    shared = tmp_path / "shared.3mf"
    shared_project(project, shared)
    expected = (
        PrusaSlicer() if technology == "fdm" else PrusaSlicerSLA()
    ).estimate(model)
    for plate_id in (1, 2):
        if technology == "fdm":
            estimate = PrusaSlicer().estimate(
                shared,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=plate_id),
            )
        else:
            estimate = PrusaSlicerSLA().estimate(
                shared,
                settings=PSSLASliceSettings(output=tmp_path, plate_id=plate_id),
            )
        assert estimate.model_material_ml == pytest.approx(
            expected.model_material_ml
        )


@pytest.mark.native_slicer
@pytest.mark.parametrize("technology", ["fdm", "sla"])
@pytest.mark.parametrize("legacy", [False, True])
def test_prusa_selects_project_plates(
    tmp_path: Path, technology: Literal["fdm", "sla"], legacy: bool
) -> None:
    # given
    models = []
    for size in (5, 8):
        path = tmp_path / f"{size}.stl"
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (size, size, 5))
        )
        models.append(path)
    engine = PrusaSlicer() if technology == "fdm" else PrusaSlicerSLA()
    root = (
        PATH_TO_PRUSA_SLICER_FDM_DATADIR
        if technology == "fdm"
        else PATH_TO_PRUSA_SLICER_SLA_DATADIR
    )
    printer = (
        root
        / "printer"
        / (
            "Bambu Lab P1P.ini"
            if technology == "fdm"
            else "Anycubic M7 Max.ini"
        )
    )
    shape = next(
        line.split(" = ", 1)[1]
        for line in printer.read_text().splitlines()
        if line.startswith("bed_shape = ")
    )
    points = [tuple(map(float, point.split("x"))) for point in shape.split(",")]
    min_x, max_x = (
        min(point[0] for point in points),
        max(point[0] for point in points),
    )
    min_y, max_y = (
        min(point[1] for point in points),
        max(point[1] for point in points),
    )
    width, height = max_x - min_x, max_y - min_y
    gap = width * 0.2 if legacy else min(100, hypot(width, height) * 0.3)
    source = engine.export_project(
        *models, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "plates.3mf"
    namespace = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ElementTree.register_namespace("", namespace)
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                document = ElementTree.fromstring(data)
                if legacy:
                    for metadata in document.findall(
                        f"{{{namespace}}}metadata"
                    ):
                        if metadata.get("name") == "Application":
                            metadata.text = "PrusaSlicer-2.8.0"
                build = document.find(f"{{{namespace}}}build")
                assert build is not None
                for index, item in enumerate(build):
                    x = min_x + width / 2 + index * (width + gap)
                    y = min_y + height / 2
                    item.set("transform", f"1 0 0 0 1 0 0 0 1 {x} {y} 0")
                data = ElementTree.tostring(
                    document, encoding="utf-8", xml_declaration=True
                )
            output.writestr(entry, data)
    original = project.read_bytes()

    # when
    for plate_id, model in enumerate(models, start=1):
        if technology == "fdm":
            settings = PSFDMSliceSettings(output=tmp_path, plate_id=plate_id)
            estimate = PrusaSlicer().estimate(project, settings=settings)
            result = PrusaSlicer().slice(project, settings=settings)
            validation = PrusaSlicer().validate_configuration(
                project, settings=settings
            )
        else:
            sla_settings = PSSLASliceSettings(
                output=tmp_path, plate_id=plate_id
            )
            estimate = PrusaSlicerSLA().estimate(project, settings=sla_settings)
            result = PrusaSlicerSLA().slice(project, settings=sla_settings)
            validation = PrusaSlicerSLA().validate_configuration(
                project, settings=sla_settings
            )
        expected = engine.estimate(model)

        # then
        assert estimate.plate_id == result.plate_id == plate_id
        assert estimate.model_material_ml == pytest.approx(
            expected.model_material_ml
        )
        assert result.estimate.model_material_ml == pytest.approx(
            estimate.model_material_ml
        )
        assert result.output_path.is_file()
        assert validation.fits
    assert project.read_bytes() == original

    verify_shared_plates(project, models[0], technology, tmp_path)


def test_prusa_rejects_unsupported_plate_operations(tmp_path: Path) -> None:
    # given
    engine = PrusaSlicer()
    model = tmp_path / "model.stl"
    project = tmp_path / "project.3mf"
    selected = PSFDMSliceSettings(output=tmp_path, plate_id=1)
    merged = PSFDMSliceSettings(
        output=tmp_path,
        plate_id=1,
        transform_options=TransformOptions(merge=True),
    )

    # when and then
    with pytest.raises(PlateOperationUnsupportedError):
        engine.slicer.selected_plate((model,), selected)
    with pytest.raises(PlateOperationUnsupportedError):
        engine.slicer.selected_plate((project,), merged)
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    with pytest.raises(PlateOperationUnsupportedError):
        engine.validate_configuration(model, settings=selected)


@pytest.mark.native_slicer
def test_prusa_selects_plate_from_real_project(tmp_path: Path) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/prusa-fdm-roundtrip.3mf"
    )
    options = PrintOptions(bed_shape=[(0, 0), (360, 0), (360, 360), (0, 360)])
    engine = PrusaSlicer()

    # when
    whole = engine.estimate(
        project, settings=PSFDMSliceSettings(output=tmp_path, options=options)
    )
    selected = engine.estimate(
        project,
        settings=PSFDMSliceSettings(
            output=tmp_path, options=options, plate_id=1
        ),
    )

    # then
    assert selected.plate_id == 1
    assert selected.model_material_ml == pytest.approx(
        whole.model_material_ml, rel=1e-4
    )

import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.orca_slicer.settings.slice_settings import (
    OrcaSlicerBBLSliceSettings,
)
from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
)
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.utils.project_3mf.inspection import inspect_3mf_structure
from slicer_engine.utils.project_3mf.paint import paint_3mf

__all__: list[str] = []


@pytest.mark.parametrize(
    ("engine", "name", "model_path", "object_id", "plate_count"),
    [
        (PrusaSlicer, "prusa-fdm-roundtrip.3mf", "3D/3dmodel.model", 1, 0),
        (
            OrcaSlicer,
            "bambu-auto-pa-line-dual.3mf",
            "3D/Objects/object_1.model",
            1,
            1,
        ),
        (
            OrcaSlicer,
            "kuwait-multiplate.3mf",
            "3D/Objects/object_1.model",
            1,
            2,
        ),
    ],
)
def test_native_backend_reads_material_painted_project(
    engine: type[PrusaSlicer] | type[OrcaSlicer],
    name: str,
    model_path: str,
    object_id: int,
    plate_count: int,
    tmp_path: Path,
) -> None:
    # given
    source = (
        Path(__file__).parents[2] / "test_data" / "models" / "three_mf" / name
    )
    region = Project3MFPaintRegion(
        model_path=model_path, object_id=object_id, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=2)
    output = tmp_path / "painted.3mf"
    slicer = engine()
    original = slicer.info(source)[0]
    original_project = inspect_3mf_structure(source)
    original_bytes = source.read_bytes()

    # when
    paint_3mf(source, edit, output_file_path=output)
    result = slicer.info(output)[0]
    painted_project = inspect_3mf_structure(output)

    # then
    assert result.volume == pytest.approx(original.volume)
    assert result.size_x == pytest.approx(original.size_x)
    assert result.size_y == pytest.approx(original.size_y)
    assert result.size_z == pytest.approx(original.size_z)
    assert source.read_bytes() == original_bytes
    assert painted_project.material_slots == original_project.material_slots
    assert painted_project.instances == original_project.instances
    assert painted_project.plates == original_project.plates
    assert len(painted_project.plates or []) == plate_count
    with ZipFile(output) as archive:
        model = ElementTree.fromstring(archive.read(model_path))
    namespace = {
        "c": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    }
    triangle = model.find(
        f"c:resources/c:object[@id='{object_id}']/c:mesh/"
        "c:triangles/c:triangle",
        namespace,
    )
    assert triangle is not None
    attribute = (
        "{http://schemas.slic3r.org/3mf/2017/06}mmu_segmentation"
        if engine is PrusaSlicer
        else "paint_color"
    )
    assert triangle.get(attribute) == "8"


@pytest.mark.native_slicer
def test_prusa_slices_painted_material(tmp_path: Path) -> None:
    # given
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/prusa-fdm-roundtrip.3mf"
    )
    model_path = "3D/3dmodel.model"
    with ZipFile(source) as archive:
        model = ElementTree.fromstring(archive.read(model_path))
    namespace = {
        "c": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    }
    obj = model.find("c:resources/c:object[@id='1']", namespace)
    assert obj is not None
    triangles = obj.findall("c:mesh/c:triangles/c:triangle", namespace)
    assert triangles
    region = Project3MFPaintRegion(
        model_path=model_path,
        object_id=1,
        triangle_indices=tuple(range(len(triangles))),
    )
    painted = tmp_path / "painted.3mf"
    paint_3mf(
        source,
        Project3MFPaintMaterial(region=region, material_slot=2),
        output_file_path=painted,
    )
    slicer = PrusaSlicer()

    # when
    settings = PSFDMSliceSettings(output=tmp_path)
    before = slicer.slice(source, settings=settings).output_path.read_text(
        errors="replace"
    )
    after = slicer.slice(painted, settings=settings).output_path.read_text(
        errors="replace"
    )

    # then
    prefix = "filament used [g]="
    original = next(
        line for line in before.splitlines() if line.startswith(prefix)
    )
    modified = next(
        line for line in after.splitlines() if line.startswith(prefix)
    )
    original_slots = [
        float(value) for value in original.removeprefix(prefix).split(",")
    ]
    modified_slots = [
        float(value) for value in modified.removeprefix(prefix).split(",")
    ]
    assert modified_slots[1] > original_slots[1]
    assert modified_slots[2] < original_slots[2]


@pytest.mark.native_slicer
def test_orca_estimation_respects_material_paint(tmp_path: Path) -> None:
    # given
    fixture = (
        Path(__file__).parents[2] / "test_data/models/three_mf/orca-badge.3mf"
    )
    source = tmp_path / "source.3mf"
    model_path = "3D/Objects/OrcaSlicer Badge Logo_47.model"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        model = ElementTree.fromstring(original.read(model_path))
        for info in original.infolist():
            data = original.read(info)
            if info.filename == "Metadata/project_settings.config":
                data = json.dumps(
                    {
                        "filament_colour": [
                            "#FF0000",
                            "#00FF00",
                            "#0000FF",
                            "#FFFF00",
                        ]
                    }
                ).encode()
            archive.writestr(info, data)
    namespace = {
        "c": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    }
    obj = model.find("c:resources/c:object[@id='37']", namespace)
    assert obj is not None
    triangles = obj.findall("c:mesh/c:triangles/c:triangle", namespace)
    assert triangles
    region = Project3MFPaintRegion(
        model_path=model_path,
        object_id=37,
        triangle_indices=tuple(range(len(triangles))),
    )
    painted = tmp_path / "painted.3mf"
    edit = Project3MFPaintMaterial(region=region, material_slot=1)
    paint_3mf(source, edit, output_file_path=painted)
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PETG @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=False,
            nozzle_temperature=[230, 230, 230, 230],
        ),
    )
    slicer = OrcaSlicer()

    # when
    before = slicer.estimate(source, settings=settings)
    after = slicer.estimate(painted, settings=settings)

    # then
    original = {
        item.filament_slot: item.material_g for item in before.filaments
    }
    modified = {item.filament_slot: item.material_g for item in after.filaments}
    assert modified[1] > original[1] + 0.01
    assert modified[2] < original[2] - 0.01

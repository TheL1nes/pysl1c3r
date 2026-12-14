import struct
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pytest

from pysl1c3r import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from pysl1c3r.core import Export3MFError
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate,
    Project3MFCreateObject,
    Project3MFCreatePart,
    Project3MFCreatePlate,
    Project3MFMaterialSlot,
    Project3MFPrinter,
    Project3MFTransform,
)
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.fixture
def model(tmp_path: Path) -> Path:
    path = tmp_path / "model.stl"
    path.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    return path


@pytest.fixture
def project(model: Path) -> Project3MFCreate:
    return Project3MFCreate(
        plates=[
            Project3MFCreatePlate(
                plate_id=1,
                objects=[
                    Project3MFCreateObject(
                        parts=[Project3MFCreatePart(file_path=model)]
                    )
                ],
            )
        ]
    )


@pytest.mark.native_slicer
def test_readme_create_and_paint_example(tmp_path: Path, model: Path) -> None:
    # given
    readme = Path("README.md").read_text()
    creation = readme.split("Create a project for PrusaSlicer FDM", 1)[1]
    painting = readme.split("## Painting 3MF regions", 1)[1]
    creation_code = creation.split("```python", 1)[1].split("```", 1)[0]
    painting_code = painting.split("```python", 1)[1].split("```", 1)[0]
    original = model.read_bytes()

    # when
    subprocess.run(
        [sys.executable, "-c", creation_code],
        cwd=tmp_path,
        check=True,
    )
    original_project = (tmp_path / "project.3mf").read_bytes()
    subprocess.run(
        [sys.executable, "-c", painting_code], cwd=tmp_path, check=True
    )
    source = inspect_3mf_structure(tmp_path / "project.3mf")
    painted = inspect_3mf_structure(tmp_path / "painted.3mf")

    # then
    assert model.read_bytes() == original
    assert (tmp_path / "project.3mf").read_bytes() == original_project
    assert painted.material_slots == source.material_slots
    assert painted.instances == source.instances
    assert painted.plates == source.plates
    mesh = source.instances[0].placed_objects[0]
    with ZipFile(tmp_path / "painted.3mf") as archive:
        assert b'paint_color="8"' in archive.read(mesh.model_path)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_create_project_with_multiple_plates(
    tmp_path: Path, engine_type: type[PrusaSlicer] | type[OrcaSlicer]
) -> None:
    # given
    models = []
    plates = []
    for index, size in enumerate((5, 8), start=1):
        model = tmp_path / f"{size}.stl"
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (size, size, 5))
        )
        models.append(model)
        plates.append(
            Project3MFCreatePlate(
                plate_id=index,
                objects=[
                    Project3MFCreateObject(
                        parts=[
                            Project3MFCreatePart(
                                file_path=model, material_slot=1
                            )
                        ],
                        transform=Project3MFTransform(
                            values=(1, 0, 0, 0, 1, 0, 0, 0, 1, 100, 100, 0)
                        ),
                    )
                ],
            )
        )
    bed = [(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)]
    project = Project3MFCreate(
        plates=list(reversed(plates)),
        material_slots=[
            Project3MFMaterialSlot(slot=1, color="#FF0000", material="PLA")
        ],
        printer=Project3MFPrinter(bed_shape_mm=bed),
    )
    engine = engine_type()
    output_directory = tmp_path / "żółć"
    output_directory.mkdir()
    output = output_directory / "projekt część.3mf"

    # when
    engine.create_project(project, output_file_path=output)
    inspection = inspect_3mf_structure(output)

    # then
    assert inspection.printers[0].bed_shape_mm == bed
    assert inspection.material_slots is not None
    assert inspection.material_slots[0].color == "#FF0000"
    assert inspection.material_slots[0].material == "PLA"
    if isinstance(engine, OrcaSlicer):
        assert inspection.plates is not None
        assert len(inspection.plates) == 2
    for plate_id, model in enumerate(models, start=1):
        if isinstance(engine, OrcaSlicer):
            result = engine.estimate(
                output, settings=OrcaSlicerBBLSliceSettings(plate_id=plate_id)
            )
        else:
            result = engine.estimate(
                output,
                settings=PSFDMSliceSettings(plate_id=plate_id, output=tmp_path),
            )
        assert result.model_material_ml == pytest.approx(
            engine.estimate(model).model_material_ml, rel=0.02
        )
    original = output.read_bytes()
    with pytest.raises(FileExistsError):
        engine.create_project(project, output_file_path=output)
    assert output.read_bytes() == original


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_create_project_preserves_parts_and_materials(
    tmp_path: Path,
    model: Path,
    engine_type: type[PrusaSlicer] | type[OrcaSlicer],
) -> None:
    # given
    parts = [
        Project3MFCreatePart(
            file_path=model,
            name=f"Part {slot}",
            material_slot=slot,
            transform=Project3MFTransform(
                values=(1, 0, 0, 0, 1, 0, 0, 0, 1, slot * 10, 0, 0)
            ),
        )
        for slot in (1, 2)
    ]
    project = Project3MFCreate(
        plates=[
            Project3MFCreatePlate(
                plate_id=1,
                objects=[Project3MFCreateObject(name="Object", parts=parts)],
            )
        ],
        material_slots=[
            Project3MFMaterialSlot(slot=1, color="#FF0000", material="PLA"),
            Project3MFMaterialSlot(slot=2, color="#00FF00", material="PETG"),
        ],
    )
    original = model.read_bytes()
    output = tmp_path / "project.3mf"

    # when
    engine_type().create_project(project, output_file_path=output)
    inspection = inspect_3mf_structure(output)

    # then
    assert model.read_bytes() == original
    assert inspection.material_slots is not None
    assert [slot.material for slot in inspection.material_slots] == [
        "PLA",
        "PETG",
    ]
    metadata = next(
        metadata
        for obj in inspection.objects
        for metadata in obj.slicer_metadata
        if metadata.name == "Object"
    )
    assert [(part.name, part.declared_extruder) for part in metadata.parts] == [
        ("Part 1", 1),
        ("Part 2", 2),
    ]
    assert engine_type().info(output)[0].size_x == pytest.approx(15)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_create_project_rejects_unsupported_settings_without_output(
    tmp_path: Path,
    project: Project3MFCreate,
    engine_type: type[PrusaSlicer] | type[OrcaSlicer],
) -> None:
    # given
    project.material_slots = [
        Project3MFMaterialSlot(slot=1, color="#FF0000"),
        Project3MFMaterialSlot(slot=2),
    ]
    engine = engine_type()
    output = tmp_path / "project.3mf"

    # when / then
    with pytest.raises(
        Export3MFError, match="Incomplete material setting: color"
    ):
        engine.create_project(project, output_file_path=output)
    assert not output.exists()
    with pytest.raises(ValueError, match="must be a 3MF file"):
        engine.create_project(
            project, output_file_path=tmp_path / "project.stl"
        )


def test_prusa_creation_requires_an_fdm_exporter(
    tmp_path: Path, project: Project3MFCreate
) -> None:
    # given
    engine = PrusaSlicer()

    # when / then
    with (
        patch.object(
            engine, "project_exporter", PrusaSlicerSLA().project_exporter
        ),
        pytest.raises(TypeError, match="requires an FDM project exporter"),
    ):
        engine.create_project(
            project, output_file_path=tmp_path / "project.3mf"
        )


@pytest.mark.native_slicer
def test_prusa_rejects_transparent_filament_color(
    tmp_path: Path, project: Project3MFCreate
) -> None:
    # given
    project.material_slots = [Project3MFMaterialSlot(slot=1, color="#FF000080")]
    output = tmp_path / "project.3mf"

    # when / then
    with pytest.raises(Export3MFError, match="colors must be RGB"):
        PrusaSlicer().create_project(project, output_file_path=output)
    assert not output.exists()


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_create_project_plate_name(
    tmp_path: Path,
    project: Project3MFCreate,
    engine_type: type[PrusaSlicer] | type[OrcaSlicer],
) -> None:
    # given
    project.plates[0].name = "My plate"
    engine = engine_type()
    output = tmp_path / "project.3mf"

    # when / then
    if isinstance(engine, PrusaSlicer):
        with pytest.raises(
            Export3MFError, match="does not support plate names"
        ):
            engine.create_project(project, output_file_path=output)
        assert not output.exists()
    else:
        engine.create_project(project, output_file_path=output)
        plates = inspect_3mf_structure(output).plates
        assert plates is not None
        assert plates[0].name == "My plate"


@pytest.mark.native_slicer
def test_orca_uses_default_colors_for_slots_without_colors(
    tmp_path: Path, project: Project3MFCreate
) -> None:
    # given
    project.material_slots = [
        Project3MFMaterialSlot(slot=1),
        Project3MFMaterialSlot(slot=2),
    ]
    project.plates[0].objects[0].parts[0].material_slot = 2
    output = tmp_path / "project.3mf"

    # when
    OrcaSlicer().create_project(project, output_file_path=output)
    slots = inspect_3mf_structure(output).material_slots

    # then
    assert slots is not None
    assert [slot.color for slot in slots] == ["#F2754E", "#F2754E"]

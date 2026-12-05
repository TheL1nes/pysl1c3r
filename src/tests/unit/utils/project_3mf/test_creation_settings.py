from pathlib import Path
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFCreate,
    Project3MFCreateObject,
    Project3MFCreatePart,
    Project3MFCreatePlate,
    Project3MFMaterialSlot,
    Project3MFPrinter,
)
from slicer_engine.utils.project_3mf.settings import read_prusa_project_settings

__all__: list[str] = []


def test_project_creation_validates_plate_and_material_references(
    tmp_path: Path,
) -> None:
    # given
    model = tmp_path / "model.stl"
    model.touch()
    part = Project3MFCreatePart(file_path=model, material_slot=1)
    plate = Project3MFCreatePlate(
        plate_id=1, objects=[Project3MFCreateObject(parts=[part])]
    )
    material = Project3MFMaterialSlot(slot=1)

    # when
    project = Project3MFCreate(plates=[plate], material_slots=[material])

    # then
    assert project.plates[0].objects[0].parts[0].material_slot == 1
    with pytest.raises(ValidationError, match="Path does not point to a file"):
        Project3MFCreatePart(file_path=tmp_path / "missing.stl")
    with pytest.raises(ValidationError, match="unknown material slot"):
        Project3MFCreate(plates=[plate])
    with pytest.raises(ValidationError, match="Plate IDs must be unique"):
        Project3MFCreate(plates=[plate, plate], material_slots=[material])
    with pytest.raises(ValidationError, match="Material slots must be unique"):
        Project3MFCreate(plates=[plate], material_slots=[material, material])
    with pytest.raises(ValidationError, match="at least three points"):
        Project3MFCreate(
            plates=[plate],
            material_slots=[material],
            printer=Project3MFPrinter(bed_shape_mm=[(0, 0), (1, 1)]),
        )
    with pytest.raises(
        ValidationError, match="nozzle diameters cannot be missing"
    ):
        Project3MFCreate(
            plates=[plate],
            material_slots=[material],
            printer=Project3MFPrinter(nozzle_diameters_mm=[None]),
        )


def test_prusa_settings_reject_duplicate_bed_shape(tmp_path: Path) -> None:
    # given
    path = tmp_path / "project.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "Metadata/Slic3r_PE.config",
            "; bed_shape = 0x0,200x0,0x200\n; bed_shape = 0x0,100x0,0x100\n",
        )

    # when / then
    with ZipFile(path) as archive, pytest.raises(ValueError, match="Duplicate"):
        read_prusa_project_settings(archive)

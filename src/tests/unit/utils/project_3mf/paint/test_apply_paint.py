import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
)
from slicer_engine.utils.project_3mf.paint import paint_3mf

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL = "3D/3dmodel.model"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    path = tmp_path / "source.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL,
            f'<model xmlns="{CORE}"><resources><object id="1" type="model">'
            '<mesh><vertices><vertex x="0" y="0" z="0"/>'
            '<vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/>'
            '</vertices><triangles><triangle v1="0" v2="1" v3="2"/>'
            "</triangles></mesh></object></resources>"
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps({"filament_colour": ["#FF0000", "#00FF00"]}),
        )
        archive.writestr("Metadata/plate_1.gcode", "unchanged")
    return path


def test_paints_copy_without_modifying_other_entries(
    project: Path, tmp_path: Path
) -> None:
    # given
    original = project.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=2)
    output = tmp_path / "painted.3mf"

    # when
    result = paint_3mf(project, edit, output_file_path=output)

    # then
    assert project.read_bytes() == original
    assert result.possibly_stale_entries == ["Metadata/plate_1.gcode"]
    with ZipFile(project) as before, ZipFile(output) as after:
        assert b'paint_color="8"' in after.read(MODEL)
        assert before.read("Metadata/project_settings.config") == after.read(
            "Metadata/project_settings.config"
        )
        assert after.read("Metadata/plate_1.gcode") == b"unchanged"


def test_invalid_triangle_does_not_create_output(
    project: Path, tmp_path: Path
) -> None:
    # given
    original = project.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(1,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=1)
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match="missing object or triangle"):
        paint_3mf(project, edit, output_file_path=output)
    assert project.read_bytes() == original
    assert not output.exists()


@pytest.mark.parametrize(
    ("name", "model_path", "object_id", "paint_attribute"),
    [
        ("prusa-fdm-roundtrip.3mf", MODEL, 1, b'slic3rpe:mmu_segmentation="8"'),
        (
            "bambu-auto-pa-line-dual.3mf",
            "3D/Objects/object_1.model",
            1,
            b'paint_color="8"',
        ),
    ],
)
def test_material_paint_on_slicer_projects(
    name: str,
    model_path: str,
    object_id: int,
    paint_attribute: bytes,
    tmp_path: Path,
) -> None:
    # given
    source = (
        Path(__file__).parents[4] / "test_data" / "models" / "three_mf" / name
    )
    region = Project3MFPaintRegion(
        model_path=model_path, object_id=object_id, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=2)
    output = tmp_path / "painted.3mf"

    # when
    paint_3mf(source, edit, output_file_path=output)

    # then
    with ZipFile(source) as before, ZipFile(output) as after:
        assert paint_attribute in after.read(model_path)
        assert before.namelist() == after.namelist()
        for entry in before.namelist():
            if entry != model_path:
                assert before.read(entry) == after.read(entry)


def test_replaces_and_removes_existing_material_paint(
    project: Path, tmp_path: Path
) -> None:
    # given
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    first = tmp_path / "first.3mf"
    second = tmp_path / "second.3mf"
    third = tmp_path / "third.3mf"
    paint_3mf(
        project,
        Project3MFPaintMaterial(region=region, material_slot=1),
        output_file_path=first,
    )

    # when
    paint_3mf(
        first,
        Project3MFPaintMaterial(region=region, material_slot=2),
        output_file_path=second,
    )
    paint_3mf(
        second,
        Project3MFPaintMaterial(region=region, material_slot=None),
        output_file_path=third,
    )

    # then
    with (
        ZipFile(first) as first_archive,
        ZipFile(second) as second_archive,
        ZipFile(third) as third_archive,
    ):
        assert b'paint_color="4"' in first_archive.read(MODEL)
        assert b'paint_color="8"' in second_archive.read(MODEL)
        assert b"paint_color=" not in third_archive.read(MODEL)


def test_paints_different_regions_with_configured_filaments(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "regions.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                triangle = b'<triangle v1="0" v2="1" v3="2"/>'
                data = data.replace(triangle, triangle * 3)
            archive.writestr(entry, data)
    first = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    second = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(1,)
    )
    output = tmp_path / "painted.3mf"

    # when
    paint_3mf(
        source,
        Project3MFPaintMaterial(region=first, material_slot=1),
        Project3MFPaintMaterial(region=second, material_slot=2),
        output_file_path=output,
    )

    # then
    with ZipFile(source) as before, ZipFile(output) as after:
        model = after.read(MODEL)
        assert model.count(b'paint_color="4"') == 1
        assert model.count(b'paint_color="8"') == 1
        assert b'<triangle v1="0" v2="1" v3="2"/>' in model
        assert before.read("Metadata/project_settings.config") == after.read(
            "Metadata/project_settings.config"
        )


@pytest.mark.parametrize(
    ("object_id", "slot", "message"),
    [
        (2, 1, "missing object"),
        (1, 3, "slot is missing or ambiguous"),
    ],
)
def test_invalid_paint_assignment_preserves_source(
    project: Path, tmp_path: Path, object_id: int, slot: int, message: str
) -> None:
    # given
    original = project.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=object_id, triangle_indices=(0,)
    )
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match=message):
        paint_3mf(
            project,
            Project3MFPaintMaterial(region=region, material_slot=slot),
            output_file_path=output,
        )
    assert project.read_bytes() == original
    assert not output.exists()


def test_ambiguous_filament_slot_is_rejected(tmp_path: Path) -> None:
    # given
    fixture = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/prusa-fdm-roundtrip.3mf"
    )
    source = tmp_path / "ambiguous.3mf"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            archive.writestr(entry, original.read(entry))
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps({"filament_colour": ["#FF0000"]}),
        )
    original_bytes = source.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match="slot is missing or ambiguous"):
        paint_3mf(
            source,
            Project3MFPaintMaterial(region=region, material_slot=1),
            output_file_path=output,
        )
    assert source.read_bytes() == original_bytes
    assert not output.exists()


def test_existing_output_is_not_overwritten(
    project: Path, tmp_path: Path
) -> None:
    # given
    output = tmp_path / "painted.3mf"
    output.write_bytes(b"existing")
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )

    # when / then
    with pytest.raises(FileExistsError):
        paint_3mf(
            project,
            Project3MFPaintMaterial(region=region, material_slot=1),
            output_file_path=output,
        )
    assert output.read_bytes() == b"existing"


def test_empty_assignments_and_invalid_output_extension_are_rejected(
    project: Path, tmp_path: Path
) -> None:
    # given
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=1)

    # when / then
    with pytest.raises(ValueError, match="At least one paint assignment"):
        paint_3mf(project, output_file_path=tmp_path / "empty.3mf")
    with pytest.raises(ValueError, match="Output must be a 3MF file"):
        paint_3mf(project, edit, output_file_path=tmp_path / "wrong.stl")


def test_slot_above_slicer_limit_is_rejected(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "many-slots.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "Metadata/project_settings.config":
                data = json.dumps(
                    {"filament_colour": ["#FFFFFF"] * 17}
                ).encode()
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "out.3mf"

    # when / then
    with pytest.raises(ValueError, match="slot exceeds slicer paint limit"):
        paint_3mf(
            source,
            Project3MFPaintMaterial(region=region, material_slot=17),
            output_file_path=output,
        )
    assert not output.exists()

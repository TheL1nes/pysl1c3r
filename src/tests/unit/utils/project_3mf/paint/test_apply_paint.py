import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPaintColor,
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


def test_color_paint_preserves_material_and_can_be_removed(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "material.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources><basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><object id="1" type="model" pid="2" pindex="0">',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    painted = tmp_path / "painted-color.3mf"
    cleared = tmp_path / "cleared-color.3mf"

    # when
    result = paint_3mf(
        source,
        Project3MFPaintMaterial(region=region, material_slot=2),
        Project3MFPaintColor(region=region, color="#FF0000"),
        output_file_path=painted,
    )
    paint_3mf(
        painted,
        Project3MFPaintColor(region=region, color=None),
        output_file_path=cleared,
    )

    # then
    assert result.unsupported_applied_color_slicers == [
        "PrusaSlicer",
        "OrcaSlicer",
    ]
    with ZipFile(painted) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert triangle is not None
        assert triangle.attrib["paint_color"] == "8"
        group = root.find(f".//*[@id='{triangle.attrib['pid']}']")
        assert group is not None
        assert group.attrib["pids"].split()[0] == "2"
    with ZipFile(cleared) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert triangle is not None
        assert triangle.attrib["pid"] == "2"
        assert triangle.attrib["paint_color"] == "8"


def test_transparent_color_requires_underlying_property(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "colored.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources><m:colorgroup xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02" id="2"><m:color color="#FFFFFF"/></m:colorgroup><object id="1" type="model" pid="2" pindex="0">',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match="Transparent color requires"):
        paint_3mf(
            source,
            Project3MFPaintColor(region=region, color="#FF000080"),
            output_file_path=output,
        )
    assert not output.exists()


def test_color_without_default_is_rejected_without_changing_original(
    project: Path, tmp_path: Path
) -> None:
    # given
    original = project.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    painted = tmp_path / "painted-color.3mf"

    # when / then
    with pytest.raises(ValueError, match="no explicit default 3MF property"):
        paint_3mf(
            project,
            Project3MFPaintColor(region=region, color="#FF0000"),
            output_file_path=painted,
        )
    assert project.read_bytes() == original
    assert not painted.exists()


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


def test_replacing_color_keeps_texture_layer_and_blending(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "textured.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
                    b'<m:colorgroup id="2"><m:color color="#FFFFFF"/></m:colorgroup>'
                    b'<m:texture2dgroup id="3" texid="4"><m:tex2coord u="0" v="0"/></m:texture2dgroup>'
                    b'<m:texture2d id="4" path="/3D/Texture/texture.png" contenttype="image/png" tilestyleu="wrap" tilestylev="wrap"/>'
                    b'<m:multiproperties id="5" pids="2 3" blendmethods="multiply"><m:multi pindices="0 0"/></m:multiproperties>'
                    b'<object id="1" type="model" pid="5" pindex="0">',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    painted = tmp_path / "painted-color.3mf"

    # when
    paint_3mf(
        source,
        Project3MFPaintColor(region=region, color="#FF0000"),
        output_file_path=painted,
    )

    # then
    with ZipFile(painted) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert triangle is not None
        group = root.find(f".//*[@id='{triangle.attrib['pid']}']")
        assert group is not None
        color_id, texture_id = group.attrib["pids"].split()
        assert texture_id == "3"
        assert group.attrib["blendmethods"] == "multiply"
        color = root.find(f".//*[@id='{color_id}']")
        assert color is not None and color[0].attrib["color"] == "#FF0000"


def test_removing_absent_color_from_uncolored_object_is_a_no_op(
    project: Path, tmp_path: Path
) -> None:
    # given
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "uncolored.3mf"

    # when
    result = paint_3mf(
        project,
        Project3MFPaintColor(region=region, color=None),
        output_file_path=output,
    )

    # then
    assert result.unsupported_applied_color_slicers == []
    with ZipFile(project) as original, ZipFile(output) as painted:
        before = ElementTree.fromstring(original.read(MODEL)).find(
            f".//{{{CORE}}}triangle"
        )
        after = ElementTree.fromstring(painted.read(MODEL)).find(
            f".//{{{CORE}}}triangle"
        )
        assert before is not None and after is not None
        assert before.attrib == after.attrib


@pytest.mark.parametrize(
    (
        "resources",
        "object_properties",
        "triangle_properties",
        "color",
        "message",
    ),
    [
        ("", 'pid="2" pindex="0"', "", "#FF0000", "property group is missing"),
        (
            '<basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials>',
            'pid="2" pindex="3"',
            "",
            "#FF0000",
            "property index is out of range",
        ),
        (
            '<basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><basematerials id="3"><base name="PETG" displaycolor="#FFFFFF"/></basematerials>',
            'pid="2" pindex="0"',
            'pid="3"',
            "#FF0000",
            "Ambiguous inherited",
        ),
        (
            '<m:multiproperties id="2" pids="3"><m:multi pindices="0"/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "references a missing group",
        ),
        (
            '<m:multiproperties id="2" pids="3"><m:multi pindices="0"/></m:multiproperties><m:multiproperties id="3" pids="2"><m:multi pindices="0"/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "Nested 3MF multiproperties",
        ),
        (
            '<basematerials id="3"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><m:multiproperties id="2" pids="3"><m:multi pindices="0"/></m:multiproperties>',
            'pid="2" pindex="1"',
            "",
            "#FF0000",
            "property index is out of range",
        ),
        (
            '<basematerials id="3"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><m:multiproperties id="2" pids="3"><m:multi pindices="4"/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "multiproperty index is out of range",
        ),
        (
            '<basematerials id="3"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><m:multiproperties id="2" pids="3"><m:multi/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "multiproperty indices are missing",
        ),
        (
            '<m:colorgroup id="2"><m:color color="#FFFFFF"/></m:colorgroup><m:colorgroup id="3"><m:color color="#000000"/></m:colorgroup><m:multiproperties id="4" pids="2 3"><m:multi pindices="0 0"/></m:multiproperties>',
            'pid="4" pindex="0"',
            "",
            "#FF0000",
            "multiple color groups",
        ),
        (
            '<m:colorgroup id="2"><m:color color="#FFFFFF"/></m:colorgroup><m:texture2dgroup id="3" texid="4"><m:tex2coord u="0" v="0"/></m:texture2dgroup><m:multiproperties id="5" pids="2 3"><m:multi pindices="0 0"/></m:multiproperties>',
            'pid="5" pindex="0"',
            "",
            None,
            "Cannot preserve 3MF layers",
        ),
        (
            '<m:colorgroup id="2" displaypropertiesid="3"><m:color color="#FFFFFF"/></m:colorgroup>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "Unsupported 3MF color group metadata",
        ),
        (
            '<m:colorgroup id="2"><m:color color="#FFFFFF" extra="preserve"/></m:colorgroup>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "Unsupported 3MF color group metadata",
        ),
        (
            '<basematerials id="3"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><m:multiproperties id="2" pids="3" extra="preserve"><m:multi pindices="0"/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "Unsupported 3MF multiproperty metadata",
        ),
        (
            '<basematerials id="3"><base name="PLA" displaycolor="#FFFFFF"/></basematerials><m:multiproperties id="2" pids="3"><m:multi pindices="0" extra="preserve"/></m:multiproperties>',
            'pid="2" pindex="0"',
            "",
            "#FF0000",
            "Unsupported 3MF multiproperty metadata",
        ),
    ],
)
def test_ambiguous_color_properties_preserve_original(
    project: Path,
    tmp_path: Path,
    resources: str,
    object_properties: str,
    triangle_properties: str,
    color: str | None,
    message: str,
) -> None:
    # given
    source = tmp_path / "ambiguous.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                before = b'<resources><object id="1" type="model">'
                after = (
                    f'<resources xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">{resources}<object id="1" type="model" {object_properties}>'
                ).encode()
                data = data.replace(before, after)
                data = data.replace(
                    b'<triangle v1="0"',
                    f'<triangle {triangle_properties} v1="0"'.encode(),
                )
            archive.writestr(entry, data)
    original_bytes = source.read_bytes()
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match=message):
        paint_3mf(
            source,
            Project3MFPaintColor(region=region, color=color),
            output_file_path=output,
        )
    assert source.read_bytes() == original_bytes
    assert not output.exists()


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


def test_removing_color_override_restores_object_default(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "colored.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
                    b'<basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials>'
                    b'<m:colorgroup id="3"><m:color color="#FF0000"/></m:colorgroup>'
                    b'<object id="1" type="model" pid="2" pindex="0">',
                ).replace(
                    b'<triangle v1="0"', b'<triangle pid="3" p1="0" v1="0"'
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "cleared.3mf"

    # when
    paint_3mf(
        source,
        Project3MFPaintColor(region=region, color=None),
        output_file_path=output,
    )

    # then
    with ZipFile(output) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        obj = root.find(f".//{{{CORE}}}object")
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert obj is not None and triangle is not None
        assert obj.attrib["pid"] == "2"
        assert "pid" not in triangle.attrib
        assert "p1" not in triangle.attrib


def test_color_paint_rejects_resource_id_exhaustion(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "last-id.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources><basematerials id="2147483647"><base name="PLA" displaycolor="#FFFFFF"/></basematerials>'
                    b'<object id="1" type="model" pid="2147483647" pindex="0">',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "painted.3mf"

    # when / then
    with pytest.raises(ValueError, match="resource ID limit"):
        paint_3mf(
            source,
            Project3MFPaintColor(region=region, color="#FF0000"),
            output_file_path=output,
        )
    assert not output.exists()


def test_removing_color_preserves_other_blending(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "layered.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
                    b'<basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials>'
                    b'<m:texture2dgroup id="3" texid="6"><m:tex2coord u="0" v="0"/></m:texture2dgroup>'
                    b'<m:colorgroup id="4"><m:color color="#FF0000"/></m:colorgroup>'
                    b'<m:texture2d id="6" path="/3D/Texture/texture.png" contenttype="image/png" tilestyleu="wrap" tilestylev="wrap"/>'
                    b'<m:multiproperties id="5" pids="2 3 4" blendmethods="multiply mix"><m:multi pindices="0 0 0"/></m:multiproperties>'
                    b'<object id="1" type="model" pid="5" pindex="0">',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0,)
    )
    output = tmp_path / "cleared.3mf"

    # when
    paint_3mf(
        source,
        Project3MFPaintColor(region=region, color=None),
        output_file_path=output,
    )

    # then
    with ZipFile(output) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert triangle is not None
        group = root.find(f'.//*[@id="{triangle.attrib["pid"]}"]')
        assert group is not None
        assert group.attrib["pids"] == "2 3"
        assert group.attrib["blendmethods"] == "multiply"


def test_shared_color_properties_are_reused_across_triangles(
    project: Path, tmp_path: Path
) -> None:
    # given
    source = tmp_path / "multiple.3mf"
    with ZipFile(project) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == MODEL:
                data = data.replace(
                    b'<resources><object id="1" type="model">',
                    b'<resources><basematerials id="2"><base name="PLA" displaycolor="#FFFFFF"/></basematerials>'
                    b'<object id="1" type="model" pid="2" pindex="0">',
                ).replace(
                    b'<triangle v1="0" v2="1" v3="2"/>',
                    b'<triangle v1="0" v2="1" v3="2"/><triangle v1="2" v2="1" v3="0"/>',
                )
            archive.writestr(entry, data)
    region = Project3MFPaintRegion(
        model_path=MODEL, object_id=1, triangle_indices=(0, 1)
    )
    output = tmp_path / "painted.3mf"

    # when
    paint_3mf(
        source,
        Project3MFPaintColor(region=region, color="#FF0000"),
        output_file_path=output,
    )

    # then
    with ZipFile(output) as archive:
        root = ElementTree.fromstring(archive.read(MODEL))
        triangles = root.findall(f".//{{{CORE}}}triangle")
        assert len(triangles) == 2
        assert triangles[0].attrib["pid"] == triangles[1].attrib["pid"]
        group = root.find(f'.//*[@id="{triangles[0].attrib["pid"]}"]')
        assert group is not None and len(group) == 1

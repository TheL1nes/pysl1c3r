from io import BytesIO
from xml.etree import ElementTree

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPaintColor,
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.normalization.paint import validate_paint
from slicer_engine.utils.project_3mf.paint.colors import ColorProperties
from slicer_engine.utils.project_3mf.paint.model import (
    ModelPaintWriter,
    TriangleEdit,
    copy_until,
    encoded_material,
)

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"


def test_finds_only_requested_triangle_and_preserves_its_attributes() -> None:
    # given
    xml = (
        f'<m:model xmlns:m="{CORE}" xmlns:ext="urn:extension">'
        '<m:resources><m:object id="3" pid="5" pindex="1"><m:mesh>'
        '<m:triangles><m:triangle v1="0" v2="1" v3="2"/>'
        '<m:triangle v1="2" v2="1" v3="3" ext:label="keep"/>'
        "</m:triangles></m:mesh></m:object></m:resources></m:model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=3, triangle_indices=(1,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=2)
    writer = ModelPaintWriter({(3, 1): TriangleEdit(material=edit)})

    # when
    writer.parse(BytesIO(xml))

    # then
    assert len(writer.patches) == 1
    patch = writer.patches[0]
    assert xml[patch.offset :].startswith(b'<m:triangle v1="2"')
    assert patch.attributes["ext:label"] == "keep"
    assert patch.namespaces["ext"] == "urn:extension"
    assert (patch.object_pid, patch.object_pindex) == ("5", "1")
    assert writer.resources_end == xml.index(b"</m:resources>")


@pytest.mark.parametrize("slot", range(1, 17))
def test_material_encoding_is_accepted_by_paint_decoder(slot: int) -> None:
    # given / when
    value = encoded_material(slot)

    # then
    validate_paint(value, max_state=16)
    assert (int(value[-1], 16) >> 2) + (
        int(value[-2], 16) if len(value) == 2 else 0
    ) == slot


def test_missing_triangle_is_rejected() -> None:
    # given
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=3, triangle_indices=(2,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=1)
    writer = ModelPaintWriter({(3, 2): TriangleEdit(material=edit)})
    xml = (
        f'<model xmlns="{CORE}"><resources><object id="3"/></resources></model>'
    )

    # when / then
    with pytest.raises(ValueError, match="missing object or triangle"):
        writer.parse(BytesIO(xml.encode()))


@pytest.mark.parametrize("slot", [None, 3])
def test_material_edit_only_changes_the_selected_triangle(
    slot: int | None,
) -> None:
    # given
    xml = (
        f'<model xmlns="{CORE}" xmlns:prusa="http://schemas.slic3r.org/3mf/2017/06">'
        '<resources><object id="3"><mesh><triangles>'
        '<triangle v1="0" v2="1" v3="2" paint_color="4"/>'
        '<triangle v1="2" v2="1" v3="3" prusa:mmu_segmentation="8" custom="a&gt;b"/>'
        "</triangles></mesh></object></resources></model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=3, triangle_indices=(1,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=slot)
    writer = ModelPaintWriter({(3, 1): TriangleEdit(material=edit)})
    source = BytesIO(xml)
    writer.parse(source)
    output = BytesIO()

    # when
    writer.write_materials(source, output)

    # then
    result = output.getvalue()
    assert b'<triangle v1="0" v2="1" v3="2" paint_color="4"/>' in result
    assert b"prusa:mmu_segmentation=" not in result
    assert b'custom="a&gt;b"' in result
    assert (b'paint_color="0C"' in result) == (slot == 3)


@pytest.mark.parametrize("namespace", ["", 'xmlns:slic3rpe="urn:other"'])
def test_prusa_paint_requires_its_namespace(namespace: str) -> None:
    # given
    xml = (
        f'<model xmlns="{CORE}" {namespace}><resources><object id="3">'
        '<mesh><triangles><triangle v1="0" v2="1" v3="2"/>'
        "</triangles></mesh></object></resources></model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=3, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=2)
    writer = ModelPaintWriter(
        {
            (3, 0): TriangleEdit(
                material=edit, material_source=Project3MFSource.PRUSA
            )
        }
    )
    source = BytesIO(xml)
    writer.parse(source)
    output = BytesIO()

    # when / then
    if namespace:
        with pytest.raises(ValueError, match="Conflicting Prusa 3MF namespace"):
            writer.write_materials(source, output)
    else:
        writer.write_materials(source, output)
        root = ElementTree.fromstring(output.getvalue())
        triangle = root.find(f".//{{{CORE}}}triangle")
        assert triangle is not None
        assert (
            triangle.attrib[
                "{http://schemas.slic3r.org/3mf/2017/06}mmu_segmentation"
            ]
            == "8"
        )


def test_declared_non_utf8_is_rejected() -> None:
    # given
    xml = f'<?xml version="1.0" encoding="ISO-8859-1"?><model xmlns="{CORE}"><resources/></model>'

    # when / then
    with pytest.raises(ValueError, match="Only UTF-8"):
        ModelPaintWriter({}).parse(BytesIO(xml.encode()))


def test_extension_content_does_not_count_as_mesh_triangles() -> None:
    # given
    xml = (
        f'<model xmlns="{CORE}" xmlns:ext="urn:extension"><resources>'
        '<object id="3"><ext:extra><object id="99"><mesh><triangles>'
        '<triangle v1="0" v2="1" v3="2"/>'
        "</triangles></mesh></object></ext:extra><mesh><triangles>"
        '<triangle v1="2" v2="3" v3="4"/>'
        "</triangles></mesh></object></resources></model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=3, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=1)
    writer = ModelPaintWriter({(3, 0): TriangleEdit(material=edit)})

    # when
    writer.parse(BytesIO(xml))

    # then
    assert len(writer.patches) == 1
    assert writer.patches[0].attributes["v1"] == "2"


@pytest.mark.parametrize(
    ("xml", "message"),
    [
        (
            '<model xmlns="urn:not-3mf"><resources/></model>',
            "Invalid 3MF model namespace",
        ),
        (
            f'<model xmlns="{CORE}"><resources><object id="1"/><object id="1"/></resources></model>',
            "Duplicate 3MF resource ID",
        ),
        (
            f'<!DOCTYPE model><model xmlns="{CORE}"><resources/></model>',
            "DTD is not permitted",
        ),
        (f'<model xmlns="{CORE}"/>', "model has no resources"),
    ],
)
def test_rejects_malformed_or_unsafe_model_xml(xml: str, message: str) -> None:
    # given
    writer = ModelPaintWriter({})

    # when / then
    with pytest.raises(ValueError, match=message):
        writer.parse(BytesIO(xml.encode()))


def test_non_utf8_model_cannot_be_written() -> None:
    # given
    xml = f'<model xmlns="{CORE}"><resources/></model>'.encode("utf-16")
    source = BytesIO(xml)
    writer = ModelPaintWriter({})
    writer.parse(source)

    # when / then
    with pytest.raises(ValueError, match="UTF-16"):
        writer.write_materials(source, BytesIO())


@pytest.mark.parametrize("inside_tag", [False, True])
def test_modified_stream_is_rejected_after_parsing(inside_tag: bool) -> None:
    # given
    xml = (
        f'<model xmlns="{CORE}"><resources><object id="1"><mesh><triangles>'
        '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>'
        "</resources></model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=1, triangle_indices=(0,)
    )
    edit = Project3MFPaintMaterial(region=region, material_slot=1)
    writer = ModelPaintWriter({(1, 0): TriangleEdit(material=edit)})
    source = BytesIO(xml)
    writer.parse(source)
    offset = writer.patches[0].offset
    source.truncate(offset + 5 if inside_tag else offset - 1)

    # when / then
    with pytest.raises(ValueError, match="Unexpected end of 3MF model"):
        writer.write_materials(source, BytesIO())


def test_missing_color_properties_are_not_silently_discarded() -> None:
    # given
    xml = (
        f'<model xmlns="{CORE}"><resources><object id="1"><mesh><triangles>'
        '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>'
        "</resources></model>"
    ).encode()
    region = Project3MFPaintRegion(
        model_path="3D/3dmodel.model", object_id=1, triangle_indices=(0,)
    )
    edit = Project3MFPaintColor(region=region, color="#FF0000")
    writer = ModelPaintWriter({(1, 0): TriangleEdit(color=edit)})
    source = BytesIO(xml)
    writer.parse(source)

    # when / then
    with pytest.raises(ValueError, match="Missing 3MF color properties"):
        writer.write_materials(source, BytesIO())


def test_missing_resource_location_cannot_produce_a_painted_model() -> None:
    # given
    writer = ModelPaintWriter({})

    # when / then
    with pytest.raises(ValueError, match="model has no resources"):
        writer.write_materials(
            BytesIO(b"<model/>"), BytesIO(), resources=b"<group/>"
        )


def test_copy_rejects_reversed_offsets() -> None:
    # given
    source = BytesIO(b"model")
    source.seek(4)

    # when / then
    with pytest.raises(ValueError, match="Invalid 3MF model offsets"):
        copy_until(source, BytesIO(), 2)


def test_color_properties_require_model_resources() -> None:
    # given
    model = ElementTree.Element(f"{{{CORE}}}model")

    # when / then
    with pytest.raises(ValueError, match="model has no resources"):
        ColorProperties(model, set())

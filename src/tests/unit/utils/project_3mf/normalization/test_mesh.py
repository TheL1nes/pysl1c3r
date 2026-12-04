from io import BytesIO
from xml.parsers import expat

import pytest

from slicer_engine.schemas.engines.project_3mf import Project3MFTransform
from slicer_engine.utils.project_3mf.normalization.mesh import PrusaMeshWriter

__all__: list[str] = []


def test_mesh_writer_preserves_paint_with_reflected_winding():
    vertices = BytesIO()
    triangles = BytesIO()
    writer = PrusaMeshWriter(
        1,
        Project3MFTransform(values=(-1, 0, 0, 0, 1, 0, 0, 0, 1, 2, 0, 0)),
        vertices,
        triangles,
        3,
    )
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = writer.start
    parser.EndElementHandler = writer.end
    parser.StartDoctypeDeclHandler = writer.doctype
    parser.Parse(
        '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        '<resources><object id="1"><mesh><vertices>'
        '<vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/>'
        '<vertex x="0" y="1" z="0"/></vertices><triangles>'
        '<triangle v1="0" v2="1" v3="2" paint_color="4" paint_fuzzy_skin="4"/>'
        "</triangles></mesh></object></resources></model>",
        True,
    )
    writer.validate(1)
    with pytest.raises(ValueError, match="triangle ranges do not cover"):
        writer.validate(2)
    assert b'x="2.0"' in vertices.getvalue()
    assert triangles.getvalue() == (
        b'<triangle v1="5" v2="4" v3="3" paint_color="4" slic3rpe:fuzzy_skin="4"/>'
    )


def test_mesh_writer_rejects_invalid_indices():
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    with pytest.raises(ValueError, match="triangle vertex index"):
        writer.write_triangle({"v1": "0", "v2": "1", "v3": "2"})


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ("<!DOCTYPE model><model/>", "DTD is not permitted"),
        (
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><object id="1"/><object id="1"/></model>',
            "Duplicate 3MF object",
        ),
        (
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><object id="1"><mesh><vertices><vertex x="nan" y="0" z="0"/></vertices></mesh></object></model>',
            "Non-finite 3MF vertex",
        ),
    ],
)
def test_mesh_reader_rejects_invalid_xml(document: str, message: str):
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = writer.start
    parser.EndElementHandler = writer.end
    parser.StartDoctypeDeclHandler = writer.doctype
    with pytest.raises(ValueError, match=message):
        parser.Parse(document, True)


@pytest.mark.parametrize(
    ("attributes", "message"),
    [
        ({"v1": "0", "v2": "1", "v3": "2", "unknown": "1"}, "Unsupported"),
        (
            {"v1": "0", "v2": "1", "v3": "2", "pid": "0"},
            "Invalid 3MF triangle property",
        ),
    ],
)
def test_mesh_reader_rejects_invalid_triangle_properties(
    attributes: dict[str, str], message: str
):
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    with pytest.raises(ValueError, match=message):
        writer.write_triangle(attributes)


def test_mesh_reader_requires_a_mesh_and_invertible_transform():
    singular = Project3MFTransform(values=(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    with pytest.raises(ValueError, match="Singular"):
        PrusaMeshWriter(1, singular, BytesIO(), BytesIO(), 0)
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    with pytest.raises(ValueError, match="no mesh"):
        writer.validate(None)

import struct
from pathlib import Path
from typing import Literal

import pytest

from slicer_engine.utils.geometry_validation import (
    validate_stl_geometry,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_validate_stl_geometry(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    file = tmp_path / "model.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + cube)
    original = file.read_bytes()
    report = validate_stl_geometry(file, backend=backend)
    assert report.findings == []
    assert report.checked == [
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "degenerate_faces",
        "non_manifold_vertices",
        "disconnected_components",
        "orientation",
    ]
    assert report.skipped == ["self_intersections"]
    assert file.read_bytes() == original

    inward = box_triangles((0, 0, 0), (8, 8, 8), inward=True)
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + inward)
    report = validate_stl_geometry(file, backend=backend)
    assert any(f.code == "inward_orientation" for f in report.findings)
    assert "orientation" in report.checked
    far_away = box_triangles(
        (1_000_000, 1_000_000, 1_000_000),
        (1_000_008, 1_000_008, 1_000_008),
        inward=True,
    )
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + far_away)
    assert any(
        f.code == "inward_orientation"
        for f in validate_stl_geometry(file, backend=backend).findings
    )

    flat = box_triangles((0, 0, 0), (8, 8, 0))
    file.write_bytes(bytes(80) + struct.pack("<I", 4) + flat[:200])
    assert "orientation" in validate_stl_geometry(file, backend=backend).skipped

    file.write_bytes(bytes(80) + struct.pack("<I", 11) + cube[:-50])
    report = validate_stl_geometry(file, backend=backend)
    assert any(f.code == "open_edges" and f.count == 3 for f in report.findings)
    assert "orientation" in report.skipped

    other = box_triangles((20, 0, 0), (28, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + cube + other)
    report = validate_stl_geometry(file, backend=backend)
    assert any(f.code == "disconnected_components" for f in report.findings)
    assert "orientation" in report.skipped

    degenerate = struct.pack("<12fH", *([0.0] * 12), 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + degenerate)
    report = validate_stl_geometry(file, backend=backend)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + cube[:50])
    report = validate_stl_geometry(file, backend=backend)
    assert any(
        f.code == "non_manifold_edges" and f.count == 3 for f in report.findings
    )
    assert all(f.code != "open_edges" for f in report.findings)
    assert "disconnected_components" in report.skipped
    assert "non_manifold_vertices" in report.skipped

    flipped = bytearray(cube)
    flipped[24:36], flipped[36:48] = flipped[36:48], flipped[24:36]
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + flipped)
    report = validate_stl_geometry(file, backend=backend)
    assert any(
        f.code == "inconsistent_winding" and f.count == 3
        for f in report.findings
    )
    assert "orientation" in report.skipped

    collinear = struct.pack("<12fH", 0, 0, 0, 20, 0, 0, 21, 0, 0, 22, 0, 0, 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + collinear)
    report = validate_stl_geometry(file, backend=backend)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    other_file = tmp_path / "model.obj"
    other_file.touch()
    with pytest.raises(ValueError, match="STL"):
        validate_stl_geometry(other_file, backend=backend)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("solid empty\nendsolid empty\n", "STL contains no triangles"),
        (
            "solid broken\nfacet normal 0 0 1\nouter loop\n"
            "vertex invalid 0 0\nvertex 1 0 0\nvertex 0 1 0\n"
            "endloop\nendfacet\nendsolid broken\n",
            "Could not read STL",
        ),
    ],
)
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_validate_stl_rejects_empty_and_malformed_meshes(
    tmp_path: Path,
    content: str,
    message: str,
    backend: Literal["prusa", "orca"],
):
    file = tmp_path / "invalid.stl"
    file.write_text(content)

    with pytest.raises(ValueError, match=message):
        validate_stl_geometry(file, backend=backend)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_short_ascii_stl_reports_open_edges(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    file = tmp_path / "triangle.stl"
    file.write_text(
        "solid triangle\nfacet normal 0 0 1\nouter loop\n"
        "vertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\n"
        "endloop\nendfacet\nendsolid triangle\n"
    )

    report = validate_stl_geometry(file, backend=backend)

    assert [(item.code, item.count) for item in report.findings] == [
        ("open_edges", 3)
    ]


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_shells_touching_at_one_vertex_are_non_manifold(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    file = tmp_path / "touching.stl"
    first = box_triangles((0, 0, 0), (8, 8, 8))
    second = box_triangles((8, 8, 8), (16, 16, 16))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + first + second)

    report = validate_stl_geometry(file, backend=backend)

    assert "non_manifold_vertices" in report.checked
    errors = [item.code for item in report.findings if item.severity == "error"]
    assert errors == ["non_manifold_vertices"]


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
@pytest.mark.parametrize("count", [1, 2, 3])
def test_short_binary_stl_reports_open_edges(
    tmp_path: Path, backend: Literal["prusa", "orca"], count: int
):
    file = tmp_path / "triangles.stl"
    triangles = box_triangles((0, 0, 0), (8, 8, 8))[: count * 50]
    file.write_bytes(bytes(80) + struct.pack("<I", count) + triangles)

    report = validate_stl_geometry(file, backend=backend)

    assert any(f.code == "open_edges" for f in report.findings)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_all_degenerate_faces_are_reported(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    file = tmp_path / "degenerate.stl"
    triangle = struct.pack("<12fH", *([0.0] * 12), 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 4) + triangle * 4)

    report = validate_stl_geometry(file, backend=backend)

    assert [(finding.code, finding.count) for finding in report.findings] == [
        ("degenerate_faces", 4)
    ]
    assert "orientation" in report.skipped


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_nonfinite_vertices_are_rejected(
    tmp_path: Path, backend: Literal["prusa", "orca"], value: float
):
    file = tmp_path / "nonfinite.stl"
    triangles = bytearray(box_triangles((0, 0, 0), (8, 8, 8)))
    struct.pack_into("<f", triangles, 12, value)
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + triangles)

    with pytest.raises(ValueError, match=r"Could not read STL|non-finite"):
        validate_stl_geometry(file, backend=backend)

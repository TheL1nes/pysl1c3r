import struct
from pathlib import Path
from typing import Literal

import pytest

from slicer_engine.utils.geometry_validation import (
    repair_stl_geometry,
    validate_geometry,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_repair_stl_preserves_source_and_reports_remaining_findings(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    source = tmp_path / "source.stl"
    output = tmp_path / "repaired.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    degenerate = struct.pack("<12fH", *([0.0] * 12), 0)
    source.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + degenerate)
    original = source.read_bytes()

    report = repair_stl_geometry(source, output_path=output, backend=backend)
    assert source.read_bytes() == original
    assert report.output_path == output
    assert any(f.code == "degenerate_faces" for f in report.before.findings)
    assert not any(f.code == "degenerate_faces" for f in report.after.findings)
    if backend == "prusa":
        assert report.changes.degenerate_facets is not None
        assert report.changes.degenerate_facets >= 1
    else:
        assert report.changes.degenerate_facets is None
    assert report.after == validate_geometry(output, backend=backend)
    with pytest.raises(FileExistsError):
        repair_stl_geometry(source, output_path=output, backend=backend)
    with pytest.raises(FileExistsError):
        repair_stl_geometry(source, output_path=source, backend=backend)
    assert source.read_bytes() == original
    with pytest.raises(ValueError, match="STL input and output"):
        repair_stl_geometry(
            source, output_path=tmp_path / "repaired.obj", backend=backend
        )

    source.write_bytes(bytes(80) + struct.pack("<I", 11) + cube[:-50])
    report = repair_stl_geometry(
        source, output_path=tmp_path / "open.stl", backend=backend
    )
    assert any(f.code == "open_edges" for f in report.before.findings)
    assert any(f.code == "open_edges" for f in report.after.findings)
    assert "self_intersections" in report.after.skipped


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_validate_geometry(tmp_path: Path, backend: Literal["prusa", "orca"]):
    file = tmp_path / "model.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + cube)
    original = file.read_bytes()
    report = validate_geometry(file, backend=backend)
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
    report = validate_geometry(file, backend=backend)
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
        for f in validate_geometry(file, backend=backend).findings
    )

    flat = box_triangles((0, 0, 0), (8, 8, 0))
    file.write_bytes(bytes(80) + struct.pack("<I", 4) + flat[:200])
    assert "orientation" in validate_geometry(file, backend=backend).skipped

    file.write_bytes(bytes(80) + struct.pack("<I", 11) + cube[:-50])
    report = validate_geometry(file, backend=backend)
    assert any(f.code == "open_edges" and f.count == 3 for f in report.findings)
    assert "orientation" in report.skipped

    other = box_triangles((20, 0, 0), (28, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + cube + other)
    report = validate_geometry(file, backend=backend)
    assert any(f.code == "disconnected_components" for f in report.findings)
    assert "orientation" in report.skipped

    degenerate = struct.pack("<12fH", *([0.0] * 12), 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + degenerate)
    report = validate_geometry(file, backend=backend)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + cube[:50])
    report = validate_geometry(file, backend=backend)
    assert any(
        f.code == "non_manifold_edges" and f.count == 3 for f in report.findings
    )
    assert all(f.code != "open_edges" for f in report.findings)
    assert "disconnected_components" in report.skipped
    assert "non_manifold_vertices" in report.skipped

    flipped = bytearray(cube)
    flipped[24:36], flipped[36:48] = flipped[36:48], flipped[24:36]
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + flipped)
    report = validate_geometry(file, backend=backend)
    assert any(
        f.code == "inconsistent_winding" and f.count == 3
        for f in report.findings
    )
    assert "orientation" in report.skipped

    collinear = struct.pack("<12fH", 0, 0, 0, 20, 0, 0, 21, 0, 0, 22, 0, 0, 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + collinear)
    report = validate_geometry(file, backend=backend)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    other_file = tmp_path / "model.unsupported"
    other_file.touch()
    with pytest.raises(ValueError, match="Unsupported model format"):
        validate_geometry(other_file, backend=backend)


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
        validate_geometry(file, backend=backend)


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

    report = validate_geometry(file, backend=backend)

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

    report = validate_geometry(file, backend=backend)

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

    report = validate_geometry(file, backend=backend)

    assert any(f.code == "open_edges" for f in report.findings)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_all_degenerate_faces_are_reported(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    file = tmp_path / "degenerate.stl"
    triangle = struct.pack("<12fH", *([0.0] * 12), 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 4) + triangle * 4)

    report = validate_geometry(file, backend=backend)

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
        validate_geometry(file, backend=backend)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
@pytest.mark.parametrize(
    "model_name",
    [
        "box.step",
        "three_mf/prusa-fdm-roundtrip.3mf",
        "three_mf/orca-badge.3mf",
    ],
)
def test_validate_existing_model_formats(
    backend: Literal["prusa", "orca"], model_name: str
):
    model = Path(__file__).parents[2] / "test_data/models" / model_name

    report = validate_geometry(model, backend=backend)

    assert "open_edges" in report.checked
    assert "self_intersections" in report.skipped


@pytest.mark.native_slicer
def test_validate_bambu_project_with_default_backend():
    model = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/bambu-auto-pa-line-dual.3mf"
    )

    report = validate_geometry(model)

    assert "open_edges" in report.checked
    with pytest.raises(RuntimeError, match="Loading of a model file failed"):
        validate_geometry(model, backend="prusa")


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_validate_open_obj(tmp_path: Path, backend: Literal["prusa", "orca"]):
    model = tmp_path / "open.obj"
    model.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")

    report = validate_geometry(model, backend=backend)

    assert any(f.code == "open_edges" and f.count == 3 for f in report.findings)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["dragonfruit", "invalid", ""])
def test_validate_rejects_unknown_backend(
    tmp_path: Path, backend: Literal["prusa", "orca"]
):
    model = tmp_path / "model.stl"
    model.touch()

    with pytest.raises(ValueError):
        validate_geometry(model, backend=backend)


@pytest.mark.native_slicer
@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_validate_stp_alias(tmp_path: Path, backend: Literal["prusa", "orca"]):
    source = Path(__file__).parents[2] / "test_data/models/box.step"
    model = tmp_path / "box.stp"
    model.write_bytes(source.read_bytes())

    report = validate_geometry(model, backend=backend)

    assert "open_edges" in report.checked

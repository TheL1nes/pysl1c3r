import lzma
import struct
from pathlib import Path

import pytest

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.utils.geometry_validation import (
    repair_stl_geometry,
    validate_stl_geometry,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_validate_sappho_reports_self_intersections(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/Sapphos_Head_Refined.positions.bin.xz"
    )
    positions = lzma.decompress(fixture.read_bytes())
    model = tmp_path / "sappho.stl"
    with model.open("wb") as output:
        output.write(bytes(80) + struct.pack("<I", len(positions) // 36))
        for offset in range(0, len(positions), 36):
            output.write(bytes(12) + positions[offset : offset + 36] + bytes(2))

    report = validate_stl_geometry(model)
    assert any(f.code == "self_intersections" for f in report.findings)
    assert "self_intersections" in report.checked
    assert "orientation" in report.skipped

    quick = validate_stl_geometry(model, check_self_intersections=False)
    assert "self_intersections" in quick.skipped
    assert all(f.code != "self_intersections" for f in quick.findings)


@pytest.mark.native_slicer
def test_repair_stl_preserves_original_and_reports_changes(tmp_path: Path):
    source = tmp_path / "model.stl"
    output = tmp_path / "repaired.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    degenerate = struct.pack("<12fH", *([0.0] * 12), 0)
    source.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + degenerate)
    original = source.read_bytes()

    report = repair_stl_geometry(source, output_path=output)
    assert source.read_bytes() == original
    assert report.output_path == output
    assert any(f.code == "degenerate_faces" for f in report.before.findings)
    assert not any(f.code == "degenerate_faces" for f in report.after.findings)
    assert report.changes.degenerate_facets >= 1
    assert report.after == validate_stl_geometry(output)

    with pytest.raises(FileExistsError):
        repair_stl_geometry(source, output_path=output)
    with pytest.raises(FileExistsError):
        repair_stl_geometry(source, output_path=source)
    with pytest.raises(ValueError, match="destination already exists"):
        prusa.repair_stl(str(source), str(source))
    assert source.read_bytes() == original
    with pytest.raises(ValueError, match="STL output"):
        repair_stl_geometry(source, output_path=tmp_path / "repaired.obj")

    source.write_bytes(bytes(80) + struct.pack("<I", 11) + cube[:-50])
    report = repair_stl_geometry(source, output_path=tmp_path / "open.stl")
    assert any(f.code == "open_edges" for f in report.before.findings)
    assert any(f.code == "open_edges" for f in report.after.findings)
    assert "self_intersections" in report.after.checked


@pytest.mark.native_slicer
def test_validate_stl_geometry(tmp_path: Path):
    file = tmp_path / "model.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + cube)
    original = file.read_bytes()
    report = validate_stl_geometry(file)
    assert report.findings == []
    assert report.checked == [
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "degenerate_faces",
        "self_intersections",
        "disconnected_components",
        "orientation",
    ]
    assert report.skipped == []
    assert file.read_bytes() == original
    quick = validate_stl_geometry(file, check_self_intersections=False)
    assert "self_intersections" in quick.skipped
    assert "orientation" in quick.skipped

    inward = box_triangles((0, 0, 0), (8, 8, 8), inward=True)
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + inward)
    report = validate_stl_geometry(file)
    assert any(f.code == "inward_orientation" for f in report.findings)
    assert "orientation" in report.checked
    repaired = repair_stl_geometry(
        file, output_path=tmp_path / "inward-fixed.stl"
    )
    assert any(f.code == "inward_orientation" for f in repaired.before.findings)
    assert all(f.code != "inward_orientation" for f in repaired.after.findings)

    far_away = box_triangles(
        (1_000_000, 1_000_000, 1_000_000),
        (1_000_008, 1_000_008, 1_000_008),
        inward=True,
    )
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + far_away)
    assert any(
        f.code == "inward_orientation"
        for f in validate_stl_geometry(file).findings
    )

    flat = box_triangles((0, 0, 0), (8, 8, 0))
    file.write_bytes(bytes(80) + struct.pack("<I", 4) + flat[:200])
    assert "orientation" in validate_stl_geometry(file).skipped

    file.write_bytes(bytes(80) + struct.pack("<I", 11) + cube[:-50])
    report = validate_stl_geometry(file)
    assert any(f.code == "open_edges" and f.count == 3 for f in report.findings)
    assert "orientation" in report.skipped

    other = box_triangles((20, 0, 0), (28, 8, 8))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + cube + other)
    report = validate_stl_geometry(file)
    assert any(f.code == "disconnected_components" for f in report.findings)
    assert "orientation" in report.skipped
    assert "self_intersections" in report.checked
    assert not any(f.code == "self_intersections" for f in report.findings)

    intersecting = box_triangles((4, 4, 4), (12, 12, 12))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + cube + intersecting)
    report = validate_stl_geometry(file)
    assert any(f.code == "self_intersections" for f in report.findings)
    assert "orientation" in report.skipped

    touching = box_triangles((8, 8, 8), (16, 16, 16))
    file.write_bytes(bytes(80) + struct.pack("<I", 24) + cube + touching)
    report = validate_stl_geometry(file)
    assert "self_intersections" in report.skipped

    degenerate = struct.pack("<12fH", *([0.0] * 12), 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + degenerate)
    report = validate_stl_geometry(file)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + cube[:50])
    report = validate_stl_geometry(file)
    assert any(
        f.code == "non_manifold_edges" and f.count == 3 for f in report.findings
    )
    assert all(f.code != "open_edges" for f in report.findings)
    assert "disconnected_components" in report.skipped

    flipped = bytearray(cube)
    flipped[24:36], flipped[36:48] = flipped[36:48], flipped[24:36]
    file.write_bytes(bytes(80) + struct.pack("<I", 12) + flipped)
    report = validate_stl_geometry(file)
    assert any(
        f.code == "inconsistent_winding" and f.count == 3
        for f in report.findings
    )
    assert "orientation" in report.skipped

    collinear = struct.pack("<12fH", 0, 0, 0, 20, 0, 0, 21, 0, 0, 22, 0, 0, 0)
    file.write_bytes(bytes(80) + struct.pack("<I", 13) + cube + collinear)
    report = validate_stl_geometry(file)
    assert any(
        f.code == "degenerate_faces" and f.count == 1 for f in report.findings
    )

    other_file = tmp_path / "model.obj"
    other_file.touch()
    with pytest.raises(ValueError, match="STL"):
        validate_stl_geometry(other_file)

    file.write_text("not a mesh")
    with pytest.raises(ValueError, match="Could not read STL"):
        validate_stl_geometry(file)


@pytest.mark.native_slicer
def test_validate_rejects_mismatched_binary_stl(tmp_path: Path):
    file = tmp_path / "truncated.stl"
    cube = box_triangles((0, 0, 0), (8, 8, 8))
    for header in (bytes(80), b"solid model".ljust(80, b" ")):
        for count in (11, 13, 2**32 - 1):
            file.write_bytes(header + struct.pack("<I", count) + cube)
            with pytest.raises(ValueError, match="facet count does not match"):
                validate_stl_geometry(file)
            with pytest.raises(ValueError, match="facet count does not match"):
                prusa.inspect_stl(str(file), True)

    data = bytearray(b"A" * (84 + 12 * 50))
    data[84] = 128
    file.write_bytes(data)
    with pytest.raises(ValueError, match="facet count does not match"):
        validate_stl_geometry(file)

    lines = ["solid cube"]
    for offset in range(0, len(cube), 50):
        vertices = struct.unpack_from("<9f", cube, offset + 12)
        lines.extend(("facet normal 0 0 0", "outer loop"))
        for index in range(0, 9, 3):
            x, y, z = vertices[index : index + 3]
            lines.append(f"vertex {x} {y} {z}")
        lines.extend(("endloop", "endfacet"))
    file.write_text("\n".join([*lines, "endsolid cube", ""]))
    assert validate_stl_geometry(file).findings == []

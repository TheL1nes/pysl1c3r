import lzma
import math
import struct
from pathlib import Path
from zipfile import ZipFile

import pytest

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.core import InvalidModelGeometryError, ModelReadError
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.orca_slicer.output import (
    ModelGeometryDiagnostics as OrcaGeometryDiagnostics,
)
from pysl1c3r.schemas.engines.prusa_slicer.output import (
    ModelGeometryDiagnostics as PrusaGeometryDiagnostics,
)
from pysl1c3r.utils.geometry_validation import (
    repair_stl_geometry,
    validate_model_geometry,
    validate_stl_geometry,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_validate_model_geometry_reports_open_part(tmp_path: Path) -> None:
    model = tmp_path / "cube.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 8))
    )
    original = PrusaSlicer().export_project(
        model, output_file_path=tmp_path / "cube.3mf"
    )
    native_geometry = orca.inspect_model_geometry(str(original))
    for schema in (PrusaGeometryDiagnostics, OrcaGeometryDiagnostics):
        result = schema.model_validate(native_geometry)
        assert result.parts[0].object_index == 0
        assert (
            result.parts[0].object_name == native_geometry.parts[0].object_name
        )
        assert result.parts[0].geometry.open_edges == 0
        assert result.placed_surface_intersections is None
        result.parts[0].object_name = "none"
        assert (
            schema.model_validate(result.model_dump()).parts[0].object_name
            == "none"
        )
    valid = validate_model_geometry(original)
    assert len(valid.parts) == 1
    assert valid.parts[0].geometry.findings == []
    assert "instance_transforms" in valid.skipped
    assert "unloaded_resources" in valid.skipped
    assert valid.placed_surface_intersections is None
    assert "placed_surface_intersections" in valid.skipped
    damaged = tmp_path / "open.3mf"
    with ZipFile(original) as source, ZipFile(damaged, "w") as destination:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == "3D/3dmodel.model":
                face = b'<triangle v1="0" v2="1" v3="2"/>'
                assert face in data
                data = data.replace(face, b"", 1)
            elif entry.filename == "Metadata/Slic3r_PE_model.config":
                data = data.replace(b'lastid="11"', b'lastid="10"')
            destination.writestr(entry, data)
    before = damaged.read_bytes()
    report = validate_model_geometry(damaged)
    assert damaged.read_bytes() == before
    assert any(
        finding.code == "open_edges"
        for finding in report.parts[0].geometry.findings
    )

    non_manifold = tmp_path / "non-manifold.3mf"
    with ZipFile(original) as source, ZipFile(non_manifold, "w") as destination:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == "3D/3dmodel.model":
                face = b'<triangle v1="0" v2="1" v3="2"/>'
                assert face in data
                data = data.replace(face, face + face, 1)
            elif entry.filename == "Metadata/Slic3r_PE_model.config":
                data = data.replace(b'lastid="11"', b'lastid="12"')
            destination.writestr(entry, data)
    report = validate_model_geometry(non_manifold)
    assert any(
        finding.code == "non_manifold_edges"
        and finding.severity == "error"
        and finding.count == 3
        for finding in report.parts[0].geometry.findings
    )
    assert "disconnected_components" in report.parts[0].geometry.skipped

    invalid = tmp_path / "invalid.3mf"
    with ZipFile(original) as source, ZipFile(invalid, "w") as destination:
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == "3D/3dmodel.model":
                data = data.replace(
                    b'<triangle v1="0" v2="1" v3="2"/>',
                    b'<triangle v1="9999" v2="1" v3="2"/>',
                    1,
                )
            destination.writestr(entry, data)
    with pytest.raises((ValueError, RuntimeError)):
        validate_model_geometry(invalid)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "filename",
    [
        "prusa-fdm-roundtrip.3mf",
        "kuwait-multiplate.3mf",
        "bambu-auto-pa-line-dual.3mf",
    ],
)
def test_validate_real_3mf_model_parts(filename: str) -> None:
    file = Path(__file__).parents[2] / "test_data/models/three_mf" / filename
    report = validate_model_geometry(file, check_self_intersections=False)
    objects = OrcaSlicer().list_preview_objects(file)
    expected = {
        (obj.object_index, part.part_index)
        for obj in objects
        for part in obj.parts
        if part.role == "model"
    }
    assert expected
    assert {
        (part.object_index, part.part_index) for part in report.parts
    } == expected
    assert all(
        "self_intersections" in part.geometry.skipped for part in report.parts
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("transform", "intersects"),
    [
        ("1 0 0 0 1 0 0 0 1 20 0 0", False),
        ("1 0 0 0 1 0 0 0 1 4 2 2", True),
        ("-1 0 0 0 1 0 0 0 1 14 2 2", True),
        ("0.5 0 0 0 0.5 0 0 0 0.5 2 2 2", False),
    ],
)
def test_placed_surface_intersections(
    tmp_path: Path, transform: str, intersects: bool
) -> None:
    model = tmp_path / "cube.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 8))
    )
    source = PrusaSlicer().export_project(
        model, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "instances.3mf"
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                item = f'<item objectid="1" transform="{transform}" printable="1"/>'.encode()
                data = data.replace(b"</build>", item + b"</build>")
            output.writestr(entry, data)

    report = validate_model_geometry(project, check_placed_surfaces=True)
    assert report.placed_surface_intersections is intersects
    assert "placed_surface_intersections" not in report.skipped
    assert "inter_part_intersections" in report.skipped
    report = validate_model_geometry(
        project, check_self_intersections=False, check_placed_surfaces=True
    )
    assert report.placed_surface_intersections is intersects
    assert all(
        "self_intersections" in part.geometry.skipped for part in report.parts
    )


@pytest.mark.native_slicer
def test_validate_obj_and_step_geometry(tmp_path: Path) -> None:
    stl = tmp_path / "cube.stl"
    stl.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 8))
    )
    stl_report = validate_model_geometry(stl, check_self_intersections=False)
    assert stl_report.source_format == "stl"
    assert len(stl_report.parts) == 1
    assert stl_report.parts[0].geometry == validate_stl_geometry(
        stl, check_self_intersections=False
    )

    obj = tmp_path / "open.obj"
    obj.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    report = validate_model_geometry(obj)
    assert report.source_format == "obj"
    assert any(
        finding.code == "open_edges" and finding.count == 3
        for finding in report.parts[0].geometry.findings
    )

    step = Path(__file__).parents[2] / "test_data/models/box.step"
    report = validate_model_geometry(step)
    assert report.source_format == "step"
    assert report.parts
    assert all(not part.geometry.findings for part in report.parts)
    assert "cad_topology" in report.skipped

    unsupported = tmp_path / "model.ply"
    unsupported.touch()
    with pytest.raises(ValueError, match="STL, BIN, 3MF, OBJ or STEP"):
        validate_model_geometry(unsupported)

    obj.write_text("v 0 0 0\nf 1 2 3\n")
    with pytest.raises((ValueError, RuntimeError)):
        validate_model_geometry(obj)
    obj.write_text("v nan 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    with pytest.raises(ValueError, match="non-finite"):
        validate_model_geometry(obj)
    obj.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 1 2\n")
    report = validate_model_geometry(obj, check_placed_surfaces=True)
    assert report.placed_surface_intersections is None
    assert "placed_surface_intersections" in report.skipped


@pytest.mark.native_slicer
def test_validate_dragonfruit_bin_geometry(tmp_path: Path) -> None:
    triangles = box_triangles((0, 0, 0), (1, 1, 1))
    positions = b"".join(
        triangles[offset + 12 : offset + 48]
        for offset in range(0, len(triangles), 50)
    )
    model = tmp_path / "model.bin"
    model.write_bytes(positions)
    report = validate_model_geometry(model)
    assert report.source_format == "bin"
    assert report.parts[0].geometry.findings == []
    assert set(report.parts[0].geometry.skipped) == {
        "orientation",
        "self_intersections",
    }
    assert model.read_bytes() == positions

    model.write_bytes(positions[36:] + bytes(36))
    findings = validate_model_geometry(model).parts[0].geometry.findings
    assert any(f.code == "open_edges" and f.count == 3 for f in findings)
    assert any(f.code == "degenerate_faces" and f.count == 1 for f in findings)

    model.write_bytes(positions + positions)
    non_manifold = validate_model_geometry(model).parts[0].geometry
    assert any(f.code == "non_manifold_edges" for f in non_manifold.findings)
    assert "disconnected_components" in non_manifold.skipped
    assert "non_manifold_vertices" in non_manifold.skipped

    model.write_bytes(
        positions[:12] + positions[24:36] + positions[12:24] + positions[36:]
    )
    findings = validate_model_geometry(model).parts[0].geometry.findings
    assert any(f.code == "inconsistent_winding" for f in findings)

    second = box_triangles((2, 0, 0), (3, 1, 1))
    model.write_bytes(
        positions
        + b"".join(
            second[offset + 12 : offset + 48]
            for offset in range(0, len(second), 50)
        )
    )
    findings = validate_model_geometry(model).parts[0].geometry.findings
    assert any(f.code == "disconnected_components" for f in findings)

    touching = box_triangles((1, 1, 1), (2, 2, 2))
    model.write_bytes(
        positions
        + b"".join(
            touching[offset + 12 : offset + 48]
            for offset in range(0, len(touching), 50)
        )
    )
    touching_report = validate_model_geometry(model).parts[0].geometry
    assert "non_manifold_vertices" in touching_report.checked
    assert any(
        f.code == "non_manifold_vertices" for f in touching_report.findings
    )

    for data in (b"", bytes(4), struct.pack("<9f", float("nan"), *([0.0] * 8))):
        model.write_bytes(data)
        with pytest.raises(InvalidModelGeometryError):
            validate_model_geometry(model)
    model.write_bytes(b"x")
    with pytest.raises(ModelReadError):
        validate_model_geometry(model)


@pytest.mark.native_slicer
def test_validate_sappho_reports_self_intersections(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/Sapphos_Head_Refined.positions.bin.xz"
    )
    positions = lzma.decompress(fixture.read_bytes())
    raw_model = tmp_path / "sappho.bin"
    raw_model.write_bytes(positions)
    raw_report = validate_model_geometry(raw_model)
    assert raw_report.parts[0].geometry.findings == []
    assert "self_intersections" in raw_report.parts[0].geometry.skipped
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
@pytest.mark.parametrize("suffix", ["stl", "obj"])
def test_validate_model_geometry_detects_vertex_only_contact(
    tmp_path: Path, suffix: str
) -> None:
    triangles = box_triangles((0, 0, 0), (1, 1, 1)) + box_triangles(
        (1, 1, 1), (2, 2, 2)
    )
    model = tmp_path / f"touching.{suffix}"
    if suffix == "stl":
        model.write_bytes(bytes(80) + struct.pack("<I", 24) + triangles)
    else:
        vertices = []
        faces = []
        for offset in range(0, len(triangles), 50):
            values = struct.unpack_from("<9f", triangles, offset + 12)
            vertices.extend(
                f"v {values[i]} {values[i + 1]} {values[i + 2]}"
                for i in (0, 3, 6)
            )
            first = len(vertices) - 2
            faces.append(f"f {first} {first + 1} {first + 2}")
        model.write_text("\n".join(vertices + faces) + "\n")

    report = validate_model_geometry(model).parts[0].geometry
    assert "non_manifold_vertices" in report.checked
    assert any(f.code == "non_manifold_vertices" for f in report.findings)
    assert "self_intersections" in report.skipped


@pytest.mark.native_slicer
def test_validate_model_geometry_detects_pinched_connected_mesh(
    tmp_path: Path,
) -> None:
    size = 7
    vertices = []
    for i in range(size):
        for j in range(size):
            u, v = 2 * math.pi * i / size, 2 * math.pi * j / size
            radius = 3 + math.cos(v)
            vertices.append(
                (radius * math.cos(u), radius * math.sin(u), math.sin(v))
            )
    vertices[3 * size + 3] = vertices[0]
    lines = [f"v {x} {y} {z}" for x, y, z in vertices]
    for i in range(size):
        for j in range(size):
            a = i * size + j + 1
            b = ((i + 1) % size) * size + j + 1
            c = ((i + 1) % size) * size + (j + 1) % size + 1
            d = i * size + (j + 1) % size + 1
            lines.extend((f"f {a} {b} {c}", f"f {a} {c} {d}"))
    model = tmp_path / "pinched.obj"
    model.write_text("\n".join(lines) + "\n")

    report = validate_model_geometry(model).parts[0].geometry
    assert any(f.code == "non_manifold_vertices" for f in report.findings)
    assert all(f.code != "disconnected_components" for f in report.findings)
    assert all(f.code != "non_manifold_edges" for f in report.findings)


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
        "non_manifold_vertices",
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
    assert "non_manifold_vertices" in report.checked
    assert all(f.code != "non_manifold_vertices" for f in report.findings)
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
    assert "non_manifold_vertices" in report.skipped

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

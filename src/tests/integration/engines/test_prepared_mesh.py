import math
import struct
from itertools import product
from pathlib import Path
from unittest.mock import Mock

import pytest

from pysl1c3r import DragonfruitSlicer, OrcaSlicer
from pysl1c3r.core import ModelReadError, NativeSlicerError
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.orca_slicer.model_info import (
    OrcaPreparedMesh,
)
from pysl1c3r.schemas.engines.orca_slicer.options import TransformOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def vertices(stl: bytes) -> list[tuple[float, float, float]]:
    result = []
    count = struct.unpack_from("<I", stl, 80)[0]
    for index in range(count):
        offset = 84 + index * 50 + 12
        for vertex in range(3):
            result.append(struct.unpack_from("<3f", stl, offset + vertex * 12))
    return result


@pytest.mark.native_slicer
def test_prepare_orca_mesh_for_dragonfruit(tmp_path: Path, monkeypatch):
    # given
    source = tmp_path / "source.stl"
    source.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((2, 3, 4), (8, 13, 24))
    )
    original = source.read_bytes()
    engine = OrcaSlicer()
    native = Mock(wraps=orca.prepare_mesh)
    monkeypatch.setattr(orca, "prepare_mesh", native)
    # when
    builder = engine.prepare_mesh(source).auto_orient().rotate_z(45).center()
    native.assert_not_called()
    result = builder.save(tmp_path / "prepared.stl")
    # then
    assert native.call_args.args[2] == [
        ("auto_orient", None),
        ("rotate_z", 45),
        ("center", None),
    ]
    reversed_order = (
        engine.prepare_mesh(source)
        .rotate_z(45)
        .auto_orient()
        .center()
        .save(tmp_path / "reversed.stl")
    )
    assert any(
        abs(left - right) > 1e-4
        for result_row, reversed_row in zip(
            result.transform, reversed_order.transform, strict=True
        )
        for left, right in zip(result_row, reversed_row, strict=True)
    )
    assert isinstance(result, OrcaPreparedMesh)
    assert source.read_bytes() == original
    assert result.geometry.volume == pytest.approx(1200)
    assert result.geometry.max_z - result.geometry.min_z == pytest.approx(6)
    assert result.geometry.min_x == pytest.approx(-result.geometry.max_x)
    assert result.geometry.min_y == pytest.approx(-result.geometry.max_y)
    assert result.geometry.min_z == pytest.approx(0, abs=1e-6)
    assert result.transform[3] == pytest.approx((0, 0, 0, 1))
    expected = [
        tuple(
            sum(
                result.transform[row][column] * (*point, 1)[column]
                for column in range(4)
            )
            for row in range(3)
        )
        for point in vertices(original)
    ]
    actual = vertices(result.output_path.read_bytes())
    expected.sort(key=lambda point: tuple(round(value, 4) for value in point))
    actual.sort(key=lambda point: tuple(round(value, 4) for value in point))
    assert len(actual) == len(expected)
    for actual_point, expected_point in zip(actual, expected, strict=True):
        assert actual_point == pytest.approx(expected_point, abs=1e-5)
    assert DragonfruitSlicer().estimate(
        result.output_path
    ).model_material_ml == pytest.approx(1.2, rel=1e-5)
    direct = engine.estimate(
        source,
        settings=OrcaSlicerBBLSliceSettings(
            transform_options=TransformOptions(orient=1, rotate=45)
        ),
    )
    prepared = engine.estimate(result.output_path)
    assert direct.model_material_ml == pytest.approx(
        prepared.model_material_ml, rel=1e-4
    )
    assert direct.estimated_print_time == pytest.approx(
        prepared.estimated_print_time, rel=1e-3
    )
    assert not list(tmp_path.glob("*.gcode"))

    unrotated = (
        engine.prepare_mesh(source).center().save(tmp_path / "unrotated.stl")
    )
    for actual_row, expected_row in zip(
        unrotated.transform,
        ((1, 0, 0, -5), (0, 1, 0, -8), (0, 0, 1, -4), (0, 0, 0, 1)),
        strict=True,
    ):
        assert actual_row == pytest.approx(expected_row)


@pytest.mark.native_slicer
def test_prepare_mesh_rejects_invalid_paths_and_rotation(tmp_path: Path):
    # given
    source = tmp_path / "source.stl"
    source.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    engine = OrcaSlicer()
    # when / then
    with pytest.raises(ValueError, match="requires an STL"):
        engine.prepare_mesh(source).save(tmp_path / "mesh.3mf")
    with pytest.raises(ValueError, match="requires an STL"):
        engine.prepare_mesh(tmp_path / "mesh.3mf").save(tmp_path / "mesh.stl")
    with pytest.raises(ValueError, match="finite"):
        engine.prepare_mesh(source).rotate_z(math.nan)
    extreme = (
        engine.prepare_mesh(source)
        .rotate_z(1e308)
        .save(tmp_path / "extreme.stl")
    )
    assert all(
        math.isfinite(value) for row in extreme.transform for value in row
    )
    with pytest.raises(FileNotFoundError):
        engine.prepare_mesh(source).save(tmp_path / "missing" / "mesh.stl")
    with pytest.raises(FileNotFoundError):
        engine.prepare_mesh(tmp_path / "missing.stl").save(
            tmp_path / "mesh.stl"
        )
    before = source.read_bytes()
    with pytest.raises(FileExistsError):
        engine.prepare_mesh(source).save(source)
    assert source.read_bytes() == before
    output = tmp_path / "existing.stl"
    output.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        engine.prepare_mesh(source).save(output)
    assert output.read_bytes() == b"keep"
    corrupt = tmp_path / "corrupt.stl"
    corrupt.write_bytes(b"corrupt")
    with pytest.raises(ModelReadError):
        engine.prepare_mesh(corrupt).save(tmp_path / "mesh.stl")


@pytest.mark.native_slicer
def test_prepare_mesh_rejects_broken_symlink(tmp_path: Path):
    # given
    source = tmp_path / "source.stl"
    source.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    target = tmp_path / "target.stl"
    broken_link = tmp_path / "broken.stl"
    broken_link.symlink_to(target)
    if not broken_link.is_symlink():
        pytest.skip("This runtime does not expose dangling symlinks to Python.")

    # when / then
    with pytest.raises(FileExistsError):
        OrcaSlicer().prepare_mesh(source).save(broken_link)
    assert not target.exists()


@pytest.mark.native_slicer
def test_prepare_mesh_cleans_up_after_native_failure(
    tmp_path: Path, monkeypatch
):
    # given
    source = tmp_path / "source.stl"
    source.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    monkeypatch.setattr(
        "pysl1c3r.engines.orca_slicer.orca.prepare_mesh",
        Mock(side_effect=ValueError("native failure")),
    )
    # when
    with pytest.raises(NativeSlicerError, match="native failure"):
        OrcaSlicer().prepare_mesh(source).save(tmp_path / "mesh.stl")
    # then
    assert sorted(path.name for path in tmp_path.iterdir()) == ["source.stl"]


@pytest.mark.native_slicer
def test_prepare_step_model_for_dragonfruit(tmp_path: Path):
    # given
    source = Path(__file__).parents[2] / "test_data" / "models" / "box.step"
    engine = OrcaSlicer()
    original = source.read_bytes()
    info = engine.info(source)[0]
    # when
    prepared = (
        engine.prepare_mesh(source)
        .auto_orient()
        .rotate_z(45)
        .center()
        .save(tmp_path / "prepared.stl")
    )
    # then
    assert source.read_bytes() == original
    assert prepared.geometry.volume == pytest.approx(info.volume, rel=1e-5)
    corners = product(
        (info.min_x, info.max_x),
        (info.min_y, info.max_y),
        (info.min_z, info.max_z),
    )
    transformed = [
        tuple(
            sum(
                prepared.transform[row][column] * (*point, 1)[column]
                for column in range(4)
            )
            for row in range(3)
        )
        for point in corners
    ]
    for axis, minimum, maximum in (
        (0, prepared.geometry.min_x, prepared.geometry.max_x),
        (1, prepared.geometry.min_y, prepared.geometry.max_y),
        (2, prepared.geometry.min_z, prepared.geometry.max_z),
    ):
        assert min(point[axis] for point in transformed) == pytest.approx(
            minimum, abs=1e-4
        )
        assert max(point[axis] for point in transformed) == pytest.approx(
            maximum, abs=1e-4
        )
    estimate = DragonfruitSlicer().estimate(prepared.output_path)
    assert estimate.model_material_ml == pytest.approx(
        info.volume / 1000, rel=1e-5
    )

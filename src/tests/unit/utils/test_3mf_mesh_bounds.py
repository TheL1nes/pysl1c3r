import tracemalloc
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_geometry import iter_3mf_mesh_bounds

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL_PATH = "3D/3dmodel.model"


def test_bounds_use_referenced_vertices_and_each_instance_transform(
    tmp_path: Path,
):
    path = tmp_path / "bounds.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}" unit="inch"><resources><object id="1"><mesh>'
            '<vertices><vertex x="0" y="0" z="0"/><vertex x="2" y="0" z="0"/>'
            '<vertex x="0" y="1" z="0"/><vertex x="99" y="99" z="99"/></vertices>'
            '<triangles><triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="2" v2="1" v3="0"/></triangles></mesh></object>'
            '</resources><build><item objectid="1" transform="0 1 0 -1 0 0 0 0 1 1 2 0"/>'
            '<item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    first, second = list(iter_3mf_mesh_bounds(project, MODEL_PATH))
    assert (first.instance_index, first.placed_index, first.triangle_count) == (
        0,
        0,
        2,
    )
    assert first.bounds is not None
    assert first.bounds.min_mm == pytest.approx((0, 50.8, 0))
    assert first.bounds.max_mm == pytest.approx((25.4, 101.6, 0))
    assert first.bounds.size_mm == pytest.approx((25.4, 50.8, 0))
    assert second.instance_index == 1
    assert second.bounds is not None
    assert second.bounds.size_mm == pytest.approx((50.8, 25.4, 0))


def test_empty_mesh_and_unrelated_model(tmp_path: Path):
    path = tmp_path / "empty.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"/></resources><build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    result = list(iter_3mf_mesh_bounds(project, MODEL_PATH))
    assert len(result) == 1
    assert result[0].triangle_count == 0
    assert result[0].bounds is None
    with pytest.raises(ValueError, match="does not belong"):
        list(iter_3mf_mesh_bounds(project, "other.model"))
    with pytest.raises(ValueError, match="positive"):
        list(iter_3mf_mesh_bounds(project, MODEL_PATH, max_vertices=0))


@pytest.mark.parametrize(
    ("mesh", "options", "error"),
    [
        (
            '<vertices><vertex x="1" y="2"/></vertices>',
            {},
            "Invalid 3MF vertex coordinates",
        ),
        (
            '<vertices><vertex x="nan" y="2" z="3"/></vertices>',
            {},
            "not finite",
        ),
        (
            '<vertices><vertex x="0" y="0" z="0"/></vertices><triangles><triangle v1="0" v2="0"/></triangles>',
            {},
            "Invalid 3MF triangle vertex index",
        ),
        (
            '<vertices><vertex x="0" y="0" z="0"/></vertices><triangles><triangle v1="0" v2="0" v3="-1"/></triangles>',
            {},
            "Invalid 3MF triangle vertex index",
        ),
        (
            '<vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/></vertices>',
            {"max_vertices": 1},
            "vertex limit",
        ),
    ],
)
def test_invalid_geometry_is_reported(
    tmp_path: Path, mesh: str, options: dict[str, int], error: str
):
    path = tmp_path / "invalid.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"><mesh>{mesh}</mesh></object></resources><build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    with pytest.raises(ValueError, match=error):
        list(iter_3mf_mesh_bounds(project, MODEL_PATH, **options))


def test_large_mesh_uses_compact_vertex_buffer(tmp_path: Path):
    path = tmp_path / "large.3mf"
    with ZipFile(path, "w") as archive:
        with archive.open(MODEL_PATH, "w") as model:
            model.write(
                f'<model xmlns="{CORE}"><resources><object id="1"><mesh><vertices>'.encode()
            )
            for _ in range(50):
                model.write(b'<vertex x="1" y="2" z="3"/>' * 1000)
            model.write(
                b'</vertices><triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources><build><item objectid="1"/></build></model>'
            )
    project = inspect_3mf_structure(path)
    tracemalloc.start()
    try:
        result = list(iter_3mf_mesh_bounds(project, MODEL_PATH))
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert result[0].triangle_count == 1
    assert peak < 8 * 1024 * 1024


@pytest.mark.parametrize(
    ("replacement", "error"),
    [
        (
            '<!DOCTYPE model [<!ENTITY x "text">]><model>&x;</model>',
            "DTD is not permitted",
        ),
        ('<model xmlns="urn:wrong"/>', "Invalid 3MF model namespace"),
        (
            f'<model xmlns="{CORE}"><resources><object id="2"/></resources></model>',
            "objects changed",
        ),
        (f'<model xmlns="{CORE}"/>', "objects changed"),
        (
            f'<model xmlns="{CORE}"><resources><object id="1"/><object id="1"/></resources></model>',
            "objects changed",
        ),
    ],
)
def test_changed_model_is_rejected(
    tmp_path: Path, replacement: str, error: str
):
    path = tmp_path / "changed.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"/></resources></model>',
        )
    project = inspect_3mf_structure(path)
    with ZipFile(path, "w") as archive:
        archive.writestr(MODEL_PATH, replacement)
    with pytest.raises(ValueError, match=error):
        list(iter_3mf_mesh_bounds(project, MODEL_PATH))


def test_duplicate_archive_entries_are_rejected(tmp_path: Path):
    path = tmp_path / "duplicate.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(MODEL_PATH, f'<model xmlns="{CORE}"/>')
    project = inspect_3mf_structure(path)
    with ZipFile(path, "a") as archive:
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr(MODEL_PATH, f'<model xmlns="{CORE}"/>')
    with pytest.raises(ValueError, match="duplicate paths"):
        list(iter_3mf_mesh_bounds(project, MODEL_PATH))


def test_transformed_coordinate_overflow_is_rejected(tmp_path: Path):
    path = tmp_path / "overflow.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"><mesh>'
            '<vertices><vertex x="1e308" y="0" z="0"/></vertices>'
            '<triangles><triangle v1="0" v2="0" v3="0"/></triangles></mesh></object>'
            '</resources><build><item objectid="1" transform="1e308 0 0 0 1 0 0 0 1 0 0 0"/>'
            "</build></model>",
        )
    project = inspect_3mf_structure(path)
    with pytest.raises(
        ValueError, match="transformed coordinate is not finite"
    ):
        list(iter_3mf_mesh_bounds(project, MODEL_PATH))

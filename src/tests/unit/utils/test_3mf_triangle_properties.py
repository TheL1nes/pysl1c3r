import tracemalloc
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_triangles import (
    iter_3mf_triangle_properties,
)

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL_PATH = "3D/3dmodel.model"
PRUSA = "http://schemas.slic3r.org/3mf/2017/06"


def test_triangle_paint_keeps_source_encodings(tmp_path: Path):
    path = tmp_path / "paint.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}" xmlns:paint="{PRUSA}"><resources>'
            '<object id="1"><mesh><triangles>'
            '<triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="0" v2="1" v3="2" paint_color="4" '
            'paint_supports="8" paint_seam="C" '
            'paint:mmu_segmentation="12" paint:custom_supports="3" '
            'paint:custom_seam="7" paint:fuzzy_skin="2"/>'
            "</triangles></mesh></object></resources>"
            '<build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    triangles = list(iter_3mf_triangle_properties(project, MODEL_PATH))
    assert len(triangles) == 1
    triangle = triangles[0]
    assert triangle.triangle_index == 1
    assert (
        triangle.bambu_paint_color,
        triangle.bambu_paint_supports,
        triangle.bambu_paint_seam,
    ) == ("4", "8", "C")
    assert (
        triangle.prusa_mmu_segmentation,
        triangle.prusa_custom_supports,
        triangle.prusa_custom_seam,
        triangle.prusa_fuzzy_skin,
    ) == ("12", "3", "7", "2")
    assert (
        len(
            list(
                iter_3mf_triangle_properties(
                    project, MODEL_PATH, include_unassigned=True
                )
            )
        )
        == 2
    )


def test_triangle_properties_retain_explicit_indices(tmp_path: Path):
    path = tmp_path / "properties.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1" pid="5" pindex="1">'
            '<mesh><vertices/><triangles><triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="0" v2="1" v3="2" p1="0" p3="2"/>'
            '<triangle v1="0" v2="1" v3="2" pid="6" p1="1" p2="2" p3="3"/>'
            '</triangles></mesh></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
    project = inspect_3mf_structure(path)
    first, second = list(iter_3mf_triangle_properties(project, MODEL_PATH))
    assert (first.model_path, first.object_id, first.triangle_index) == (
        MODEL_PATH,
        1,
        1,
    )
    assert (
        first.property_group_id,
        first.first_property_index,
        first.second_property_index,
        first.third_property_index,
    ) == (None, 0, None, 2)
    assert (
        second.triangle_index,
        second.property_group_id,
        second.first_property_index,
        second.second_property_index,
        second.third_property_index,
    ) == (2, 6, 1, 2, 3)


def test_triangle_properties_stream_without_retaining_mesh(tmp_path: Path):
    path = tmp_path / "many-triangles.3mf"
    with ZipFile(path, "w") as archive:
        with archive.open(MODEL_PATH, "w") as model:
            model.write(
                f'<model xmlns="{CORE}"><resources><object id="1"><mesh><triangles>'.encode()
            )
            for _ in range(25):
                model.write(b'<triangle v1="0" v2="1" v3="2" p1="0"/>' * 1000)
            model.write(
                b'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>'
            )
    project = inspect_3mf_structure(path)
    tracemalloc.start()
    try:
        count = sum(
            1 for _ in iter_3mf_triangle_properties(project, MODEL_PATH)
        )
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert count == 25_000
    assert peak < 8 * 1024 * 1024


def test_triangle_properties_reject_unrelated_model(tmp_path: Path):
    path = tmp_path / "empty.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(MODEL_PATH, f'<model xmlns="{CORE}"/>')
    project = inspect_3mf_structure(path)
    assert list(iter_3mf_triangle_properties(project, MODEL_PATH)) == []
    with pytest.raises(ValueError, match="does not belong"):
        list(iter_3mf_triangle_properties(project, "other.model"))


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
def test_triangle_reader_rejects_changed_model(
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
        list(iter_3mf_triangle_properties(project, MODEL_PATH))


def test_triangle_reader_rejects_duplicate_entries(tmp_path: Path):
    path = tmp_path / "duplicate.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(MODEL_PATH, f'<model xmlns="{CORE}"/>')
    project = inspect_3mf_structure(path)
    with ZipFile(path, "a") as archive:
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr(MODEL_PATH, f'<model xmlns="{CORE}"/>')
    with pytest.raises(ValueError, match="duplicate paths"):
        list(iter_3mf_triangle_properties(project, MODEL_PATH))

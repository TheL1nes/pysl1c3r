from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_geometry import (
    iter_3mf_mesh_bounds,
    iter_3mf_prusa_part_bounds,
)

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"


@pytest.mark.native_slicer
def test_bambu_printable_mesh_bounds_match_native_orca():
    path = FIXTURES / "bambu-auto-pa-line-dual.3mf"
    project = inspect_3mf_structure(path)
    bounds = [
        item.bounds
        for item in iter_3mf_mesh_bounds(project, "3D/Objects/object_1.model")
        if item.object_id == 1 and item.bounds is not None
    ]
    assert len(bounds) == 8
    minimum = tuple(
        min(item.min_mm[axis] for item in bounds) for axis in range(3)
    )
    maximum = tuple(
        max(item.max_mm[axis] for item in bounds) for axis in range(3)
    )
    native = OrcaSlicer().info(path)[0]
    assert minimum == pytest.approx(
        (native.min_x, native.min_y, native.min_z), abs=0.001
    )
    assert maximum == pytest.approx(
        (native.max_x, native.max_y, native.max_z), abs=0.001
    )


def test_prusa_raw_mesh_bounds_preserve_each_instance():
    path = FIXTURES / "prusa-fdm-roundtrip.3mf"
    project = inspect_3mf_structure(path)
    first, second = list(iter_3mf_mesh_bounds(project, project.root_model_path))
    assert (first.object_id, first.instance_index) == (1, 0)
    assert first.bounds is not None
    assert first.bounds.size_mm == pytest.approx((54.8635941, 61.5942764, 36.0))
    assert (second.object_id, second.instance_index) == (2, 1)
    assert second.bounds is not None
    assert second.bounds.size_mm == pytest.approx(
        (109.6041489, 69.38159659, 36.0)
    )


@pytest.mark.native_slicer
def test_prusa_model_part_bounds_match_native_mesh():
    path = FIXTURES / "prusa-fdm-roundtrip.3mf"
    project = inspect_3mf_structure(path)
    parts = list(iter_3mf_prusa_part_bounds(project, project.root_model_path))
    bounds = [
        part.bounds
        for part in parts
        if part.part.kind == "ModelPart" and part.bounds is not None
    ]
    assert len(bounds) == 3
    assert {part.part.kind for part in parts} == {
        "ModelPart",
        "NegativeVolume",
        "ParameterModifier",
    }
    native = PrusaSlicer().info(path)[0]
    assert tuple(
        min(item.min_mm[axis] for item in bounds) for axis in range(3)
    ) == pytest.approx((native.min_x, native.min_y, native.min_z), abs=0.001)
    assert tuple(
        max(item.max_mm[axis] for item in bounds) for axis in range(3)
    ) == pytest.approx((native.max_x, native.max_y, native.max_z), abs=0.001)

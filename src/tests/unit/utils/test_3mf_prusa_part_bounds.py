from pathlib import Path
from zipfile import ZipFile

import pytest

import slicer_engine.utils.project_3mf_geometry as geometry
from slicer_engine.schemas.engines.project_3mf import (
    Project3MFObjectMetadata,
    Project3MFPart,
    Project3MFPartBoundsStatus,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_geometry import iter_3mf_prusa_part_bounds

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL_PATH = "3D/3dmodel.model"


def test_separate_parts_and_instances(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    path = tmp_path / "parts.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"><mesh>'
            '<vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/>'
            '<vertex x="0" y="1" z="0"/><vertex x="10" y="0" z="0"/>'
            '<vertex x="12" y="0" z="0"/><vertex x="10" y="2" z="0"/></vertices>'
            '<triangles><triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="3" v2="4" v3="5"/></triangles></mesh></object><object id="2"/>'
            '</resources><build><item objectid="1"/><item objectid="1" '
            'transform="1 0 0 0 1 0 0 0 1 5 0 0"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    assert list(iter_3mf_prusa_part_bounds(project, MODEL_PATH)) == []
    project.objects[0].slicer_metadata.append(
        Project3MFObjectMetadata(
            source=Project3MFSource.PRUSA,
            parts=[
                Project3MFPart(
                    name="model",
                    kind="ModelPart",
                    first_triangle=0,
                    last_triangle=0,
                ),
                Project3MFPart(
                    name="negative",
                    kind="NegativeVolume",
                    first_triangle=1,
                    last_triangle=1,
                ),
                Project3MFPart(name="unknown"),
            ],
        )
    )
    results = list(iter_3mf_prusa_part_bounds(project, MODEL_PATH))
    assert len(results) == 6
    assert results[0].bounds is not None
    assert results[0].bounds.min_mm == pytest.approx((0, 0, 0))
    assert results[1].bounds is not None
    assert results[1].bounds.min_mm == pytest.approx((5, 0, 0))
    assert results[2].part.kind == "NegativeVolume"
    assert results[2].bounds is not None
    assert results[2].bounds.min_mm == pytest.approx((10, 0, 0))
    assert results[2].bounds.max_mm == pytest.approx((12, 2, 0))
    assert results[3].bounds is not None
    assert results[3].bounds.min_mm == pytest.approx((15, 0, 0))
    assert results[0].triangle_count == 1
    assert results[4].status == Project3MFPartBoundsStatus.MISSING_RANGE
    assert results[4].triangle_count is None
    assert results[4].bounds is None
    monkeypatch.setattr(geometry, "MAX_PART_BITMAP_BYTES", 0)
    with pytest.raises(ValueError, match="bitmap memory limit"):
        list(iter_3mf_prusa_part_bounds(project, MODEL_PATH))


@pytest.mark.parametrize(
    ("first", "last", "message"), [(1, 0, "Invalid"), (0, 2, "exceeds")]
)
def test_invalid_part_ranges(
    tmp_path: Path, first: int, last: int, message: str
):
    path = tmp_path / "invalid.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><object id="1"/></resources><build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    project.objects[0].slicer_metadata.append(
        Project3MFObjectMetadata(
            source=Project3MFSource.PRUSA,
            parts=[Project3MFPart(first_triangle=first, last_triangle=last)],
        )
    )
    with pytest.raises(ValueError, match=message):
        list(iter_3mf_prusa_part_bounds(project, MODEL_PATH))

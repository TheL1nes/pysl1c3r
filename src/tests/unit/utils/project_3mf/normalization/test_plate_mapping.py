from pathlib import Path

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.normalization.plates import (
    prusa_plate_translations,
)

__all__: list[str] = []


def test_real_bambu_plate_translation():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    assert project.printers[0].bed_shape_mm == [
        (0, 0),
        (256, 0),
        (256, 256),
        (0, 256),
    ]
    translations = prusa_plate_translations(project)
    assert translations[0] == pytest.approx((0, 0))
    assert translations[1] == pytest.approx((48.8, 0))


def test_fractional_bed_size_uses_orca_plate_spacing():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    project.printers[0].bed_shape_mm = [
        (0, 0),
        (256.5, 0),
        (256.5, 256.5),
        (0, 256.5),
    ]
    assert prusa_plate_translations(project)[1] == pytest.approx((49.3, 0))


def test_missing_bed_shape_is_rejected():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    project.printers[0].bed_shape_mm = None
    with pytest.raises(ValueError, match="bed shape"):
        prusa_plate_translations(project)


@pytest.mark.parametrize(
    "change", ["id", "size", "empty", "unresolved", "duplicate", "no_plates"]
)
def test_ambiguous_plate_layout_is_rejected(change: str):
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    assert project.plates is not None
    if change == "id":
        project.plates[1].plate_id = 3
    elif change == "size":
        project.printers[0].bed_shape_mm = [(0, 0), (0, 0)]
    elif change == "empty":
        project.plates[1].instances.clear()
    elif change == "unresolved":
        project.plates[1].instances[0].build_item_index = None
    elif change == "duplicate":
        project.plates[1].instances[0].build_item_index = (
            project.plates[0].instances[0].build_item_index
        )
    else:
        project.plates = []
    with pytest.raises(ValueError):
        prusa_plate_translations(project)

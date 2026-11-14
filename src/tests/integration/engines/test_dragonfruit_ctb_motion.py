import json
import struct
from pathlib import Path

import pytest

from pysl1c3r import DragonfruitSlicer
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
    SliceJob,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

uvtools = pytest.importorskip("pysl1c3r.engines.uvtools", exc_type=ImportError)


@pytest.mark.native_slicer
def test_ctb_single_stage_motion_matches_estimate(tmp_path: Path) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(
            auto_supports=False,
            layer_height_mm=0.05,
            wait_before_exposure_s=0.5,
            wait_after_exposure_s=0.2,
        ),
        job=SliceJob(
            source_width_px=64,
            source_height_px=64,
            width_px=64,
            height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
            output_format=".ctb",
        ),
    )
    result = DragonfruitSlicer().slice(model, settings=settings)
    data = result.output_path.read_bytes()
    parameters = struct.unpack_from("<I", data, 84)[0]
    normal_lift = struct.unpack_from("<f", data, parameters + 8)[0]
    assert settings.estimate is not None
    assert normal_lift == pytest.approx(settings.estimate.lift_distance_mm)
    assert result.estimate.layers == 8
    # UVTools adds a fixed five-minute overhead to its calculated print time.
    assert uvtools.metadata(result.output_path).seconds == pytest.approx(
        result.estimate.estimated_print_time + 300, abs=0.05
    )

    settings.job.metadata_json = json.dumps(
        {"ctb": {"settingsMode": "twostage", "liftDistance2Mm": 3}}
    )
    two_stage = DragonfruitSlicer().slice(model, settings=settings)
    data = two_stage.output_path.read_bytes()
    parameters = struct.unpack_from("<I", data, 84)[0]
    normal_lift = struct.unpack_from("<f", data, parameters + 8)[0]
    assert normal_lift == pytest.approx(settings.estimate.lift_distance_mm + 3)

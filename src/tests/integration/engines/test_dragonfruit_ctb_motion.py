import json
import struct
from pathlib import Path

import pytest

from pysl1c3r import DragonfruitSlicer
from pysl1c3r.core import UnsupportedCtbTimingError
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
    EstimateSettings,
    SliceJob,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

CTB_LAYER_TABLE_OFFSET = 64
CTB_LAYER_DEFINITION_SIZE = 36
CTB_IMAGE_OFFSET_FIELD = 12
CTB_EXTENDED_DEFINITION_SIZE = 84
CTB_RETRACT_HEIGHT_2_FIELD = 60

uvtools = pytest.importorskip("pysl1c3r.engines.uvtools", exc_type=ImportError)


@pytest.mark.native_slicer
@pytest.mark.parametrize("auto_supports", [False, True])
def test_ctb_single_stage_motion_matches_estimate(
    tmp_path: Path, auto_supports: bool
) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(
            auto_supports=auto_supports,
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
    volume_ml, weight_g, cost = struct.unpack_from("<3f", data, parameters + 20)
    assert volume_ml == pytest.approx(result.estimate.material_ml)
    assert weight_g == pytest.approx(result.estimate.material_g)
    assert cost == 0
    assert uvtools.metadata(
        result.output_path
    ).stored_milliliters == pytest.approx(result.estimate.material_ml)
    assert uvtools.metadata(result.output_path).stored_seconds == pytest.approx(
        result.estimate.estimated_print_time, abs=0.5
    )
    assert result.estimate.layers == (108 if auto_supports else 8)
    if auto_supports:
        assert result.estimate.support_material_ml is not None
        assert result.estimate.support_material_ml > 0
    for version in ("v2", "v3", "v4", "v5", "v5enc"):
        settings.job.format_version = version
        if version in ("v2", "v3"):
            with pytest.raises(
                UnsupportedCtbTimingError, match="cannot encode waits after"
            ):
                DragonfruitSlicer().slice(model, settings=settings)
            settings.estimate.wait_after_exposure_s = 0
            for override, message in (
                ({"waitTimeAfterLiftSec": 1}, "cannot encode waits after"),
                (
                    {
                        "waitTimeBottomLayerCount": 100,
                        "bottomWaitTimeBeforeCureSec": 0.2,
                    },
                    "separate bottom wait layer count",
                ),
                (
                    {"settingsMode": "twostage", "liftDistance2Mm": 1},
                    "cannot encode this motion",
                ),
                ({"liftSpeedMmMin": 0}, "requires positive motion speeds"),
            ):
                settings.job.metadata_json = json.dumps({"ctb": override})
                with pytest.raises(UnsupportedCtbTimingError, match=message):
                    DragonfruitSlicer().slice(model, settings=settings)
            settings.job.metadata_json = "{}"
        engine = DragonfruitSlicer()
        estimate = engine.estimate(model, settings=settings)
        archive = engine.slice(model, settings=settings)
        assert estimate.estimated_print_time == pytest.approx(
            archive.estimate.estimated_print_time, abs=0.001
        )
        report = uvtools.metadata(archive.output_path)
        if version != "v5enc":
            assert report.stored_milliliters == pytest.approx(
                archive.estimate.material_ml
            )
            assert report.stored_seconds == pytest.approx(
                archive.estimate.estimated_print_time, abs=0.5
            )
            assert report.seconds == pytest.approx(
                archive.estimate.estimated_print_time + 300, abs=0.5
            )
            if version in ("v2", "v3"):
                settings.estimate.wait_before_exposure_s = 0
                for override in (
                    {"settingsMode": "twostage", "liftDistance2Mm": 1},
                    {"bottomRetractSpeedMmMin": 120},
                    {"retractSpeed2MmMin": 90},
                    {"bottomRetractSpeed2MmMin": 90},
                ):
                    settings.job.metadata_json = json.dumps({"ctb": override})
                    with pytest.raises(
                        UnsupportedCtbTimingError,
                        match="cannot encode this motion",
                    ):
                        DragonfruitSlicer().slice(model, settings=settings)
                settings.job.metadata_json = "{}"
                settings.estimate.wait_before_exposure_s = 0.5
        else:
            assert report.seconds == pytest.approx(
                archive.estimate.estimated_print_time + 300, abs=0.5
            )
        settings.estimate.wait_after_exposure_s = 0.2
    settings.job.format_version = None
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
    report = uvtools.metadata(two_stage.output_path)
    assert report.stored_seconds == pytest.approx(report.seconds - 300, abs=0.5)

    settings.job.metadata_json = json.dumps(
        {
            "ctb": {
                "bottomLayerCount": 2,
                "transitionLayerCount": 2,
                "bottomExposureSec": 20,
                "normalExposureSec": 4,
                "lightOffDelaySec": 40,
            }
        }
    )
    transition = DragonfruitSlicer().slice(model, settings=settings)
    report = uvtools.metadata(transition.output_path)
    assert transition.estimate.estimated_print_time == pytest.approx(
        report.seconds - 300, abs=0.1
    )
    assert report.stored_seconds == pytest.approx(report.seconds - 300, abs=0.5)


@pytest.mark.native_slicer
@pytest.mark.parametrize("version", ["v4", "v5", "v3enc", "v4enc", "v5enc"])
@pytest.mark.parametrize(
    ("bottom_retract", "expected_seconds"), [(1, 253.1), (3, 259.1)]
)
def test_ctb_bottom_retract_distance(
    tmp_path: Path, version: str, bottom_retract: int, expected_seconds: float
) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(auto_supports=False, layer_height_mm=0.05),
        job=SliceJob(
            format_version=version,
            source_width_px=64,
            source_height_px=64,
            width_px=64,
            height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
            metadata_json=json.dumps(
                {
                    "ctb": {
                        "settingsMode": "twostage",
                        "liftDistance2Mm": 3,
                        "bottomLiftDistance2Mm": 3,
                        "bottomLiftSpeed2MmMin": 60,
                        "retractDistance2Mm": 1,
                        "bottomRetractHeight2Mm": bottom_retract,
                        "retractSpeed2MmMin": 60,
                        "bottomRetractSpeed2MmMin": 60,
                    }
                }
            ),
        ),
    )
    engine = DragonfruitSlicer()
    estimate = engine.estimate(model, settings=settings)
    assert estimate.estimated_print_time == pytest.approx(
        expected_seconds, abs=0.02
    )
    assert not list(tmp_path.glob("*.ctb"))
    result = engine.slice(model, settings=settings)
    assert result.estimate.estimated_print_time == pytest.approx(
        estimate.estimated_print_time, abs=0.001
    )
    report = uvtools.metadata(result.output_path)
    assert report.seconds == pytest.approx(expected_seconds + 300, abs=0.1)
    if version in ("v4", "v5"):
        assert report.stored_seconds == round(expected_seconds)
        data = result.output_path.read_bytes()
        table = struct.unpack_from("<I", data, CTB_LAYER_TABLE_OFFSET)[0]
        for layer, expected in ((0, bottom_retract), (5, 1)):
            image_offset = struct.unpack_from(
                "<I",
                data,
                table
                + layer * CTB_LAYER_DEFINITION_SIZE
                + CTB_IMAGE_OFFSET_FIELD,
            )[0]
            retract_distance = struct.unpack_from(
                "<f",
                data,
                image_offset
                - CTB_EXTENDED_DEFINITION_SIZE
                + CTB_RETRACT_HEIGHT_2_FIELD,
            )[0]
            assert retract_distance == pytest.approx(expected)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "version", ["v2", "v3", "v4", "v5", "v3enc", "v4enc", "v5enc"]
)
@pytest.mark.parametrize(
    "override",
    [
        {"liftSpeedMmMin": 0},
        {"bottomLiftSpeedMmMin": 0},
        {
            "retractSpeedMmMin": 0,
            "bottomRetractSpeedMmMin": 0,
            "retractSpeed2MmMin": 0,
            "bottomRetractSpeed2MmMin": 0,
        },
    ],
)
def test_ctb_rejects_zero_speed_for_motion(
    tmp_path: Path, version: str, override: dict[str, int]
) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(
            auto_supports=False, wait_before_exposure_s=0
        ),
        job=SliceJob(
            format_version=version,
            source_width_px=64,
            source_height_px=64,
            width_px=64,
            height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
            metadata_json=json.dumps({"ctb": override}),
        ),
    )
    engine = DragonfruitSlicer()
    with pytest.raises(
        UnsupportedCtbTimingError, match="positive motion speed"
    ):
        engine.estimate(
            model, settings=settings, output_mesh=tmp_path / "supported.stl"
        )
    assert not (tmp_path / "supported.stl").exists()
    with pytest.raises(
        UnsupportedCtbTimingError, match="positive motion speed"
    ):
        engine.slice(model, settings=settings)
    assert not list(tmp_path.glob("*.ctb"))


@pytest.mark.native_slicer
@pytest.mark.parametrize("version", ["v5", "v5enc"])
def test_ctb_allows_unused_normal_speed(tmp_path: Path, version: str) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.2))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(
            auto_supports=False, wait_before_exposure_s=0
        ),
        job=SliceJob(
            format_version=version,
            source_width_px=64,
            source_height_px=64,
            width_px=64,
            height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
            metadata_json=json.dumps({"ctb": {"liftSpeedMmMin": 0}}),
        ),
    )
    result = DragonfruitSlicer().slice(model, settings=settings)
    assert result.estimate.layers == 4
    assert result.output_path.is_file()

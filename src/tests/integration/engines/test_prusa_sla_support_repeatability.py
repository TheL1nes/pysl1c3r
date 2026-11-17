import struct
from pathlib import Path

import pytest

from pysl1c3r import PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_support_density_affects_material(tmp_path: Path) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (15, 15, 3))
    )
    slicer = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=1))
    weights = []
    for density in (50, 150):
        settings = PSSLASliceSettings(
            output=tmp_path,
            options=PrintOptions(
                supports_enable=True,
                support_tree_type="default",
                support_points_density_relative=density,
                pad_enable=False,
            ),
        )
        weights.append(
            slicer.estimate(model, settings=settings).support_material_g
        )
    assert 0 < weights[0] < weights[1]


@pytest.mark.native_slicer
def test_support_estimates_repeat_with_multiple_threads(tmp_path: Path) -> None:
    model = (
        Path(__file__).resolve().parents[2]
        / "test_data/raw_data/fdm_stls/75mm_frances (1).stl"
    )
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrintOptions(
            sla_archive_format="SL1",
            display_pixels_x=256,
            display_pixels_y=256,
            supports_enable=True,
            support_tree_type="default",
            pad_enable=True,
        ),
    )
    weights = [
        PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=threads))
        .estimate(model, settings=settings)
        .support_material_g
        for threads in (2, 1)
    ]
    assert weights[0] > 0
    assert weights == pytest.approx(
        [weights[0]] * len(weights), rel=0, abs=1e-8
    )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "model_name", ["75mm_frances (1).stl", "CaliCat_Platform.stl"]
)
def test_branching_support_estimate_matches_export(
    tmp_path: Path, model_name: str
) -> None:
    model = (
        Path(__file__).resolve().parents[2]
        / "test_data/raw_data/fdm_stls"
        / model_name
    )
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrintOptions(
            sla_archive_format="SL1",
            display_pixels_x=256,
            display_pixels_y=256,
            supports_enable=True,
            support_tree_type="branching",
            pad_enable=True,
        ),
    )
    engine = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=1))
    estimate = engine.estimate(model, settings=settings)
    exported = engine.slice(model, settings=settings).estimate
    assert estimate.support_material_ml is not None
    assert estimate.support_material_ml > 0
    assert exported.support_material_ml == pytest.approx(
        estimate.support_material_ml, rel=0, abs=0.00001
    )


@pytest.mark.native_slicer
def test_support_volume_matches_official_box_export(tmp_path: Path) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    slicer = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=1))
    results = []
    for enabled, pad in ((False, False), (True, False), (True, True)):
        settings = PSSLASliceSettings(
            output=tmp_path,
            options=PrintOptions(
                sla_archive_format="SL1",
                display_pixels_x=256,
                display_pixels_y=256,
                supports_enable=enabled,
                pad_enable=pad,
                hollowing_enable=False,
                layer_height=0.05,
                initial_layer_height=0.05,
                elefant_foot_compensation=0,
                support_object_elevation=5,
            ),
        )
        results.append(slicer.estimate(model, settings=settings))

    assert results[0].model_material_ml == pytest.approx(0.5, abs=0.000001)
    assert results[1].model_material_ml == pytest.approx(0.5, abs=0.000001)
    assert results[0].support_material_ml == 0
    assert results[1].support_material_ml == pytest.approx(
        0.038581, abs=0.000001
    )
    assert results[0].estimated_print_time == pytest.approx(1091.8, abs=0.00001)
    assert results[1].estimated_print_time == pytest.approx(1836.8, abs=0.00001)
    assert results[2].model_material_ml == pytest.approx(0.5, abs=0.000001)
    assert results[2].support_material_ml == pytest.approx(
        0.284142, abs=0.000001
    )
    assert results[2].estimated_print_time == pytest.approx(1985.8, abs=0.00001)


@pytest.mark.native_slicer
def test_hollow_support_volume_matches_official_export(tmp_path: Path) -> None:
    model = tmp_path / "hollow-box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (20, 20, 20))
    )
    slicer = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=1))
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrintOptions(
            sla_archive_format="SL1",
            display_pixels_x=256,
            display_pixels_y=256,
            supports_enable=True,
            pad_enable=False,
            hollowing_enable=True,
            layer_height=0.05,
            initial_layer_height=0.05,
            elefant_foot_compensation=0,
            support_object_elevation=5,
        ),
    )
    result = slicer.estimate(model, settings=settings)

    assert result.model_material_ml == pytest.approx(3.351861, abs=0.00002)
    assert result.support_material_ml == pytest.approx(0.099357, abs=0.000001)
    assert result.estimated_print_time == pytest.approx(4071.8, abs=0.00001)

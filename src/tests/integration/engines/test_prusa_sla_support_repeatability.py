from pathlib import Path

import pytest

from pysl1c3r import PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions

__all__: list[str] = []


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

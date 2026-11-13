from pathlib import Path

import pytest

from slicer_engine import PrusaSlicerSLA
from slicer_engine.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions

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

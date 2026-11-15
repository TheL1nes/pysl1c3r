from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SupportOptions,
)

__all__: list[str] = []


@pytest.mark.native_slicer
def test_bambu_p2s_estimate_matches_orca_reference() -> None:
    model = (
        Path(__file__).parents[2]
        / "test_data/raw_data/fdm_stls/CaliCat_Platform.stl"
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            threads=2,
            printer="Bambu Lab P2S 0.4 nozzle",
            filaments=["Bambu PLA Basic @BBL P2S"],
            process="0.20mm Standard @BBL P2S",
        )
    )
    settings = OrcaSlicerBBLSliceSettings(
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(
                enable_support=False, support_type="normal(auto)"
            )
        )
    )
    estimate = engine.estimate(model, settings=settings)
    assert estimate.material_g == pytest.approx(2.07, abs=0.0051)
    assert estimate.material_ml == pytest.approx(1.65, abs=0.0051)
    assert estimate.estimated_print_time == pytest.approx(947, abs=1.01)

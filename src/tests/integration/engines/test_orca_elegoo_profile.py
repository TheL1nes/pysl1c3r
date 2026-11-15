from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerElegooSlicerSettings,
    OrcaSlicerElegooSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SupportOptions,
)

__all__: list[str] = []


@pytest.mark.native_slicer
def test_elegoo_giga_estimate_matches_orca_reference() -> None:
    model = (
        Path(__file__).parents[2]
        / "test_data/raw_data/fdm_stls/CaliCat_Platform.stl"
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerElegooSlicerSettings(threads=2)
    )
    settings = OrcaSlicerElegooSliceSettings(
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(
                enable_support=False, support_type="normal(auto)"
            )
        )
    )
    estimate = engine.estimate(model, settings=settings)
    assert estimate.material_g == pytest.approx(2.36, abs=0.0051)
    assert estimate.material_ml == pytest.approx(1.89, abs=0.0051)
    assert estimate.estimated_print_time == pytest.approx(399, abs=1.01)

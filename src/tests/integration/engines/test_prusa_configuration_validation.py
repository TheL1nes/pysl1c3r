from pathlib import Path

import pytest

from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions

__all__: list[str] = []


@pytest.mark.native_slicer
def test_prusa_configuration_validation_without_slicing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_if_sliced() -> None:
        pytest.fail("Configuration validation must not slice")

    monkeypatch.setattr(prusa, "run", fail_if_sliced)
    fdm = PrusaSlicer()
    sla = PrusaSlicerSLA()
    assert fdm.validate_configuration().valid
    assert sla.validate_configuration().valid

    invalid_fdm = fdm.validate_configuration(
        settings=PSFDMSliceSettings(
            output=tmp_path, options=PrintOptions(layer_height=0)
        )
    )
    assert not invalid_fdm.valid
    assert len(invalid_fdm.errors) == 1
    assert "layer-height" in invalid_fdm.errors[0].message
    assert invalid_fdm.skipped == ("model", "profile_compatibility")

    invalid_sla = sla.validate_configuration(
        settings=PSSLASliceSettings(
            output=tmp_path, options=PrintOptions(exposure_time=10000)
        )
    )
    assert not invalid_sla.valid
    assert len(invalid_sla.errors) == 1
    assert "Exposition time" in invalid_sla.errors[0].message
    assert invalid_sla.skipped == ("model", "profile_compatibility")
    assert sla.validate_configuration().valid

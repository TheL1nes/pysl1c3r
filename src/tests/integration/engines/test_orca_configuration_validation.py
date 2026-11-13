import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.engines.orca_slicer import orca
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_configuration_validation_without_slicing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_sliced() -> None:
        pytest.fail("Configuration validation must not slice")

    monkeypatch.setattr(orca, "run", fail_if_sliced)
    engine = OrcaSlicer()
    assert engine.validate_configuration().valid
    invalid = engine.validate_configuration(
        settings=OrcaSlicerBBLSliceSettings(
            options=PrintOptions(layer_height=0, filament_diameter=[0.5])
        )
    )
    assert not invalid.valid
    assert {error.setting for error in invalid.errors} >= {
        "layer_height",
        "filament_diameter",
    }
    assert all(error.message for error in invalid.errors)
    assert invalid.skipped == ("model", "profile_compatibility")
    assert engine.validate_configuration().valid

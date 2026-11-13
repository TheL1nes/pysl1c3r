import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.engines.orca_slicer import orca
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_configuration_validation_without_slicing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_sliced() -> None:
        pytest.fail("Configuration validation must not slice")

    monkeypatch.setattr(orca, "run", fail_if_sliced)
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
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
    assert invalid.skipped == ("model", "profile_vendor")
    assert engine.validate_configuration().valid


@pytest.mark.native_slicer
def test_orca_profile_compatibility_reports_each_filament() -> None:
    default = OrcaSlicer().validate_configuration()
    assert any(error.setting == "filaments[0]" for error in default.errors)
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    result = engine.validate_configuration(
        settings=OrcaSlicerBBLSliceSettings(
            process="0.20mm Standard @BBL A1",
            filaments=["Bambu PLA Basic @BBL X1C", "Bambu PLA Basic @BBL A1"],
        )
    )
    assert not result.valid
    fields = {error.setting for error in result.errors}
    assert "process" in fields
    assert "filaments[1]" in fields
    assert "filaments[0]" not in fields


@pytest.mark.native_slicer
def test_orca_unevaluable_profile_condition_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    profiles = [
        {"type": "machine", "name": "Printer"},
        {
            "type": "process",
            "name": "Process",
            "compatible_printers_condition": "unknown_setting > 0",
        },
        {"type": "filament", "name": "Filament"},
    ]
    paths = []
    for index, profile in enumerate(profiles):
        path = tmp_path / f"{index}.json"
        path.write_text(json.dumps(profile))
        paths.append(str(path))
    result = orca.check_orca_profile_compatibility(
        "{}", paths, "Printer", "Process", ["Filament"]
    )
    assert not result.checked
    assert not result.errors
    monkeypatch.setattr(
        orca, "check_orca_profile_compatibility", Mock(return_value=result)
    )
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    assert "profile_compatibility" in engine.validate_configuration().skipped
    monkeypatch.undo()

    Path(paths[1]).write_text('{"type":"process","name":"Process"}')
    Path(paths[2]).write_text(
        '{"type":"filament","name":"Filament","compatible_prints":["Other"]}'
    )
    result = orca.check_orca_profile_compatibility(
        "{}", paths, "Printer", "Process", ["Filament"]
    )
    assert result.checked
    assert result.errors == [
        ("filaments[0]", "Filament is incompatible with the selected process")
    ]

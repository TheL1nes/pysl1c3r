from pathlib import Path

import pytest

from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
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
    assert invalid_fdm.skipped == ("model", "profile_vendor")

    invalid_sla = sla.validate_configuration(
        settings=PSSLASliceSettings(
            output=tmp_path, options=PrintOptions(exposure_time=10000)
        )
    )
    assert not invalid_sla.valid
    assert len(invalid_sla.errors) == 1
    assert "Exposition time" in invalid_sla.errors[0].message
    assert invalid_sla.skipped == ("model", "profile_vendor")
    assert sla.validate_configuration().valid


@pytest.mark.native_slicer
def test_prusa_profile_compatibility(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = PrusaSlicer()
    directories = tuple(
        tmp_path / name for name in ("printer", "print", "filament")
    )
    for source, target, name in zip(
        engine.slicer.profile_directories,
        directories,
        ("Bambu Lab P1P", "P1P Standard - 0.20mm", "Bambu PLA"),
        strict=True,
    ):
        target.mkdir()
        (target / f"{name}.ini").write_text(
            (source / f"{name}.ini").read_text()
        )
    monkeypatch.setattr(engine.slicer, "profile_directories", directories)
    assert engine.validate_configuration().valid

    profile = directories[1] / "P1P Standard - 0.20mm.ini"
    original = profile.read_text()
    profile.write_text(
        original.replace(
            'compatible_printers = "Bambu Lab P1P";"Bambu Lab P1P w Bed Leveling"',
            'compatible_printers = "Another printer"',
        )
    )
    result = engine.validate_configuration()
    assert not result.valid
    assert any(error.setting == "print_profile" for error in result.errors)

    profile.write_text(
        original.replace(
            'compatible_printers = "Bambu Lab P1P";"Bambu Lab P1P w Bed Leveling"',
            "compatible_printers =",
        ).replace(
            "compatible_printers_condition =",
            "compatible_printers_condition = unknown_setting > 0",
        )
    )
    result = engine.validate_configuration()
    assert "profile_compatibility" in result.skipped

    missing = PrusaSlicer(
        slicer_settings=PSFDMSlicerSettings(printer_profile=None)
    )
    assert "profile_compatibility" in missing.validate_configuration().skipped


@pytest.mark.native_slicer
def test_prusa_sla_material_condition_uses_effective_print_settings(
    tmp_path: Path,
) -> None:
    result = PrusaSlicerSLA().validate_configuration(
        settings=PSSLASliceSettings(
            output=tmp_path, options=PrintOptions(layer_height=0.1)
        )
    )
    assert not result.valid
    assert any(error.setting == "material_profile" for error in result.errors)

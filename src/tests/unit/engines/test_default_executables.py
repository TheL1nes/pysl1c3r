from pathlib import Path
from unittest.mock import Mock

import pytest
from uvtools.core import UVToolsSettings

from slicer_engine import OrcaSlicer, PrusaSlicerFDM, PrusaSlicerSLA
from slicer_engine.engines.orca_slicer import wrapper as orca_wrapper
from slicer_engine.engines.prusa_slicer import wrapper as prusa_wrapper
from slicer_engine.engines.prusa_slicer.sla import (
    PSSLAModelValidator,
    PSSLASlicer,
)
from slicer_engine.engines.prusa_slicer.sla import slicer as sla_module
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSLASlicerSettings,
)


@pytest.mark.parametrize("explicit", [True, False])
def test_wrappers_apply_discovery_only_without_explicit_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, explicit: bool
) -> None:
    configured = tmp_path / "configured"
    configured.touch(mode=0o755)
    for variable in ("ORCA_SLICER_PATH", "PRUSA_SLICER_PATH", "UV_TOOLS_PATH"):
        monkeypatch.setenv(variable, str(configured))
    supplied = tmp_path / "supplied"
    supplied.touch(mode=0o755)
    expected = supplied if explicit else configured
    discovery = Mock(
        side_effect=AssertionError("Explicit settings must bypass discovery")
    )
    if explicit:
        monkeypatch.setattr(orca_wrapper, "resolve_orca_slicer_path", discovery)
        monkeypatch.setattr(
            prusa_wrapper, "resolve_prusa_slicer_path", discovery
        )
        monkeypatch.setattr(sla_module, "resolve_uv_tools_path", discovery)
    orca = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(slicer_path=supplied)
        if explicit
        else None
    )
    fdm = PrusaSlicerFDM(
        slicer_settings=PSFDMSlicerSettings(slicer_path=supplied)
        if explicit
        else None
    )
    sla = PrusaSlicerSLA(
        slicer_settings=PSSLASlicerSettings(slicer_path=supplied)
        if explicit
        else None,
        uvtools_settings=UVToolsSettings(uvtools_path=supplied)
        if explicit
        else None,
    )
    assert orca.slicer_settings.slicer_path == expected
    assert fdm.slicer_settings.slicer_path == expected
    assert sla.slicer_settings.slicer_path == expected
    discovery.assert_not_called()


@pytest.mark.parametrize("explicit", [True, False])
def test_sla_component_preserves_uvtools_override(
    monkeypatch: pytest.MonkeyPatch,
    ps_sla_slicer_settings: PSSLASlicerSettings,
    ps_sla_model_validator: PSSLAModelValidator,
    tmp_path: Path,
    explicit: bool,
) -> None:
    configured = tmp_path / "configured"
    configured.touch(mode=0o755)
    monkeypatch.setenv("UV_TOOLS_PATH", str(configured))
    factory = Mock()
    monkeypatch.setattr(sla_module, "UVTools", factory)
    supplied_path = tmp_path / "supplied"
    supplied_path.touch(mode=0o755)
    supplied = UVToolsSettings(uvtools_path=supplied_path)
    PSSLASlicer(
        slicer_settings=ps_sla_slicer_settings,
        model_validator=ps_sla_model_validator,
        uvtools_settings=supplied if explicit else None,
    )
    factory.assert_called_once_with(
        uvtools_settings=supplied
        if explicit
        else UVToolsSettings(uvtools_path=configured)
    )

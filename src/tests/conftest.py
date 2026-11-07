import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.engines.orca_slicer.project_exporter import (
    OrcaSlicerProjectExporter,
)
from slicer_engine.engines.prusa_slicer.fdm import (
    PSFDMProjectExporter,
)
from slicer_engine.engines.prusa_slicer.sla import (
    PSSLAProjectExporter,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSLASlicerSettings,
)
from tests.test_data.raw_data import ORCA_SLICER_PATH, PRUSA_SLICER_PATH

__all__ = [
    "engine",
    "orca_slicer_project_exporter",
    "orca_slicer_settings",
    "ps_fdm_project_exporter",
    "ps_fdm_slicer_settings",
    "ps_sla_project_exporter",
    "ps_sla_slicer_settings",
]


@pytest.fixture(params=["prusa", "orca"])
def engine(
    request: pytest.FixtureRequest,
    ps_fdm_slicer_settings: PSFDMSlicerSettings,
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
) -> PrusaSlicer | OrcaSlicer:
    if request.param == "prusa":
        return PrusaSlicer(slicer_settings=ps_fdm_slicer_settings)
    return OrcaSlicer(slicer_settings=orca_slicer_settings)


@pytest.fixture
def ps_fdm_slicer_settings() -> PSFDMSlicerSettings:
    return PSFDMSlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_sla_slicer_settings() -> PSSLASlicerSettings:
    return PSSLASlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_fdm_project_exporter(
    ps_fdm_slicer_settings: PSFDMSlicerSettings,
) -> PSFDMProjectExporter:
    return PSFDMProjectExporter(slicer_settings=ps_fdm_slicer_settings)


@pytest.fixture
def ps_sla_project_exporter(
    ps_sla_slicer_settings: PSSLASlicerSettings,
) -> PSSLAProjectExporter:
    return PSSLAProjectExporter(slicer_settings=ps_sla_slicer_settings)


@pytest.fixture
def orca_slicer_settings() -> OrcaSlicerBBLSlicerSettings:
    return OrcaSlicerBBLSlicerSettings(slicer_path=ORCA_SLICER_PATH)


@pytest.fixture
def orca_slicer_project_exporter(
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
) -> OrcaSlicerProjectExporter:
    return OrcaSlicerProjectExporter(slicer_settings=orca_slicer_settings)

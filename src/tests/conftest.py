import pytest

from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.engines.orca_slicer.model_validator import (
    OrcaSlicerModelValidator,
)
from slicer_engine.engines.orca_slicer.project_exporter import (
    OrcaSlicerProjectExporter,
)
from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.engines.prusa_slicer.common import PSModelInfo
from slicer_engine.engines.prusa_slicer.fdm import (
    PSFDMModelValidator,
    PSFDMProjectExporter,
    PSFDMSlicer,
)
from slicer_engine.engines.prusa_slicer.sla import PSSLAProjectExporter
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSLASlicerSettings,
    PSSlicerSettings,
)
from tests.test_data.raw_data import ORCA_SLICER_PATH, PRUSA_SLICER_PATH


# Prusa Slicer Fixtures
@pytest.fixture
def ps_slicer_settings():
    return PSSlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_fdm_slicer_settings():
    return PSFDMSlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_sla_slicer_settings():
    return PSSLASlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_model_info(ps_fdm_slicer_settings):
    return PSModelInfo(slicer_settings=ps_fdm_slicer_settings)


@pytest.fixture
def ps_fdm_model_validator(ps_fdm_slicer_settings, ps_model_info):
    return PSFDMModelValidator(
        slicer_settings=ps_fdm_slicer_settings, model_info=ps_model_info
    )


@pytest.fixture
def ps_fdm_slicer(ps_fdm_slicer_settings, ps_fdm_model_validator):
    return PSFDMSlicer(
        slicer_settings=ps_fdm_slicer_settings,
        model_validator=ps_fdm_model_validator,
    )


@pytest.fixture
def ps_fdm_project_exporter(ps_fdm_slicer_settings):
    return PSFDMProjectExporter(slicer_settings=ps_fdm_slicer_settings)


@pytest.fixture
def ps_sla_project_exporter(ps_sla_slicer_settings):
    return PSSLAProjectExporter(slicer_settings=ps_sla_slicer_settings)


# Orca Slicer Fixtures


@pytest.fixture
def orca_slicer_slicer(orca_slicer_settings, orca_slicer_model_validator):
    return OrcaSlicerSlicer(
        slicer_settings=orca_slicer_settings,
        model_validator=orca_slicer_model_validator,
    )


@pytest.fixture
def orca_slicer_model_validator(orca_slicer_settings, orca_slicer_model_info):
    return OrcaSlicerModelValidator(
        slicer_settings=orca_slicer_settings, model_info=orca_slicer_model_info
    )


@pytest.fixture
def orca_slicer_model_info(orca_slicer_settings):
    return OrcaSlicerModelInfo(slicer_settings=orca_slicer_settings)


@pytest.fixture
def orca_slicer_settings():
    return OrcaSlicerBBLSlicerSettings(slicer_path=ORCA_SLICER_PATH)


@pytest.fixture
def orca_slicer_project_exporter(orca_slicer_settings):
    return OrcaSlicerProjectExporter(slicer_settings=orca_slicer_settings)

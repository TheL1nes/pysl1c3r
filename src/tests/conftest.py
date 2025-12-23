import pytest

from slicer_engine.engines.prusa_slicer.fdm.slicer import PSFDMSlicer
from slicer_engine.engines.prusa_slicer.model_info import PSModelInfo
from slicer_engine.engines.prusa_slicer.model_validator import (
    PSFDMModelValidator,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSlicerSettings,
)
from tests.test_data.raw_data import PRUSA_SLICER_PATH


@pytest.fixture
def ps_slicer_settings():
    return PSSlicerSettings(slicer_path=PRUSA_SLICER_PATH)


@pytest.fixture
def ps_fdm_slicer_settings():
    return PSFDMSlicerSettings(slicer_path=PRUSA_SLICER_PATH)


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

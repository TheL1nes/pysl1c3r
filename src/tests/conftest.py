import pytest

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

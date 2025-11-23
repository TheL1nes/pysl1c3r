import pytest

from slicer_engine.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)


@pytest.fixture
def ps_slicer_settings():
    return PSSlicerSettings(slicer_path="prusa-slicer")

import pytest

from slicer_engine.core import LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX
from slicer_engine.schemas import (
    PSSlicerSettings,
)
from slicer_engine.utils import get_prusa_slicer


@pytest.fixture
def ps_slicer_settings():
    return PSSlicerSettings(
        slicer_path=get_prusa_slicer(
            version=LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX
        )
    )

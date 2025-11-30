from pathlib import Path

import pytest

from slicer_engine.engines.prusa_slicer.fdm.slicer import PSFDMSlicer
from tests.test_data.raw_data import (
    FDM_STLS_FILES_TO_SLICE,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    FDM_STLS_FILES_TO_SLICE,
)
async def test_prusa_slicer_info(file: Path, ps_fdm_slicer_settings):
    # given
    ps_fdm_slicer = PSFDMSlicer(slicer_settings=ps_fdm_slicer_settings)
    # when
    result = await ps_fdm_slicer.slice(file)
    # then
    assert result

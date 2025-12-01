from pathlib import Path

import pytest

from slicer_engine.core.exceptions.prusa_slicer import BasePrusaSlicerError
from slicer_engine.engines.prusa_slicer.fdm.slicer import PSFDMSlicer
from tests.test_data.raw_data import (
    BAD_FDM_STLS_FILES_TO_SLICE,
    FDM_STLS_FILES_TO_SLICE,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    FDM_STLS_FILES_TO_SLICE,
)
async def test_prusa_slicer_slice(file: Path, ps_fdm_slicer_settings):
    # given
    ps_fdm_slicer = PSFDMSlicer(slicer_settings=ps_fdm_slicer_settings)
    # when
    result = await ps_fdm_slicer.slice(file)
    # then
    assert result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    BAD_FDM_STLS_FILES_TO_SLICE,
)
async def test_prusa_slicer_slice_error(file: Path, ps_fdm_slicer_settings):
    # given
    ps_fdm_slicer = PSFDMSlicer(slicer_settings=ps_fdm_slicer_settings)
    # when
    with pytest.raises(BasePrusaSlicerError):
        # then
        await ps_fdm_slicer.slice(file)

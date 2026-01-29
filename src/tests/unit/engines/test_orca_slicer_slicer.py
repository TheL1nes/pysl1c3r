from pathlib import Path

import pytest

from slicer_engine.core import BaseSlicerError
from tests.test_data.raw_data import (
    BAD_FDM_STLS_FILES_TO_SLICE,
    FDM_STLS_FILES_TO_SLICE,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    FDM_STLS_FILES_TO_SLICE,
)
async def test_orca_slicer_slice(file: Path, orca_slicer_slicer):
    # given
    # when
    result = await orca_slicer_slicer.slice(file)
    # then
    assert result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    BAD_FDM_STLS_FILES_TO_SLICE,
)
async def test_orca_slicer_slice_error(file: Path, orca_slicer_slicer):
    # given
    # when
    with pytest.raises(BaseSlicerError):
        # then
        await orca_slicer_slicer.slice(file)

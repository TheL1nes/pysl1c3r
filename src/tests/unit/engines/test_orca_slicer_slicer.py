from pathlib import Path

import pytest

from slicer_engine.core import BaseSlicerError
from tests.test_data.raw_data import (
    BAD_FDM_STLS_FILES_TO_SLICE,
    FDM_STLS_FILES_TO_SLICE,
    ORCA_SLICER_EXCLUDED_FROM_ERROR_TEST,
    ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    [
        f
        for f in FDM_STLS_FILES_TO_SLICE
        if f.name not in ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST
    ],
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
    [
        f
        for f in BAD_FDM_STLS_FILES_TO_SLICE
        if f.name not in ORCA_SLICER_EXCLUDED_FROM_ERROR_TEST
    ],
)
async def test_orca_slicer_slice_error(file: Path, orca_slicer_slicer):
    # given
    # when
    with pytest.raises(BaseSlicerError):
        # then
        await orca_slicer_slicer.slice(file)

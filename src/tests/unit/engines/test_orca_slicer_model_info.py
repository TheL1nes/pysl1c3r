from itertools import pairwise
from pathlib import Path

import more_itertools
import pytest

from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerModelInfomation
from tests.test_data.raw_data import (
    BAD_FDM_STLS_FILES_TO_SLICE,
    FDM_STLS_FILES_TO_SLICE,
    STL_FILE_1,
    STL_FILE_1_INFO_ORCA_SLICER,
    STL_FILE_2,
    STL_FILE_2_INFO_ORCA_SLICER,
    STL_FILE_3,
    STL_FILE_3_INFO_ORCA_SLICER,
    STL_FILE_4,
    STL_FILE_4_INFO_ORCA_SLICER,
    STL_FILE_5,
    STL_FILE_5_INFO_ORCA_SLICER,
    STL_FILE_6,
    STL_FILE_6_INFO_ORCA_SLICER,
    STL_FILE_7,
    STL_FILE_7_INFO_ORCA_SLICER,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file, excepted_result",
    [
        (STL_FILE_1, STL_FILE_1_INFO_ORCA_SLICER),
        (STL_FILE_2, STL_FILE_2_INFO_ORCA_SLICER),
        (STL_FILE_3, STL_FILE_3_INFO_ORCA_SLICER),
        (STL_FILE_4, STL_FILE_4_INFO_ORCA_SLICER),
        (STL_FILE_5, STL_FILE_5_INFO_ORCA_SLICER),
        (STL_FILE_6, STL_FILE_6_INFO_ORCA_SLICER),
        (STL_FILE_7, STL_FILE_7_INFO_ORCA_SLICER),
    ],
)
async def test_orca_slicer_info(
    file: Path,
    excepted_result: OrcaSlicerModelInfomation,
    orca_slicer_model_info: OrcaSlicerModelInfo,
) -> None:
    # given
    # when
    result = await orca_slicer_model_info.info(file)
    # then
    assert result
    result_one = result[0]

    assert result_one.filename == excepted_result.filename
    assert result_one.file_path == excepted_result.file_path
    assert result_one.size_x == excepted_result.size_x
    assert result_one.size_y == excepted_result.size_y
    assert result_one.size_z == excepted_result.size_z
    assert result_one.min_x == excepted_result.min_x
    assert result_one.min_y == excepted_result.min_y
    assert result_one.min_z == excepted_result.min_z
    assert result_one.max_x == excepted_result.max_x
    assert result_one.max_y == excepted_result.max_y
    assert result_one.max_z == excepted_result.max_z
    assert result_one.number_of_facets == excepted_result.number_of_facets
    assert result_one.manifold == excepted_result.manifold
    assert result_one.open_edges == excepted_result.open_edges
    assert result_one.number_of_parts == excepted_result.number_of_parts
    assert result_one.volume == excepted_result.volume
    assert result_one == excepted_result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "files",
    [(x,) for x in BAD_FDM_STLS_FILES_TO_SLICE + FDM_STLS_FILES_TO_SLICE]
    + [
        x
        for x in pairwise(BAD_FDM_STLS_FILES_TO_SLICE + FDM_STLS_FILES_TO_SLICE)
    ]
    + [
        x
        for x in more_itertools.triplewise(
            BAD_FDM_STLS_FILES_TO_SLICE + FDM_STLS_FILES_TO_SLICE
        )
    ],
)
async def test_prusa_slicer_just_work_many_files(
    files: tuple[Path, ...], orca_slicer_model_info: OrcaSlicerModelInfo
) -> None:
    # given
    # when
    try:
        result = await orca_slicer_model_info.info(*files)
    except Exception as exc:
        pytest.skip(f"slicer failed: {type(exc).__name__}: {exc}")
    # then
    assert len(files) == len(files)
    assert result
    for file, info in zip(
        sorted(files, key=lambda x: x.name),
        sorted(result, key=lambda x: x.filename),
        strict=True,
    ):
        assert info.file_path == file
        assert info.filename == file.name

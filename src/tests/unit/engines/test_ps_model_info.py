from pathlib import Path

import pytest

from slicer_engine.engines import PSModelInfo
from slicer_engine.schemas.engines.prusa_slicer import PSModelInfomation
from tests.test_data.raw_data import (
    STL_FILE_1,
    STL_FILE_1_INFO,
    STL_FILE_2,
    STL_FILE_2_INFO,
    STL_FILE_3,
    STL_FILE_3_INFO,
    STL_FILE_4,
    STL_FILE_4_INFO,
    STL_FILE_5,
    STL_FILE_5_INFO,
    STL_FILE_6,
    STL_FILE_6_INFO,
    STL_FILE_7,
    STL_FILE_7_INFO,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file, excepted_result",
    [
        (STL_FILE_1, STL_FILE_1_INFO),
        (STL_FILE_2, STL_FILE_2_INFO),
        (STL_FILE_3, STL_FILE_3_INFO),
        (STL_FILE_4, STL_FILE_4_INFO),
        (STL_FILE_5, STL_FILE_5_INFO),
        (STL_FILE_6, STL_FILE_6_INFO),
        (STL_FILE_7, STL_FILE_7_INFO),
    ],
)
async def test_prusa_slicer_info(
    file: Path, excepted_result: PSModelInfomation, ps_slicer_settings
):
    # given
    ps_model_info = PSModelInfo(slicer_settings=ps_slicer_settings)
    # when
    result = await ps_model_info.info(file)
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
    assert result_one.facets_reversed == excepted_result.facets_reversed
    assert result_one.backwards_edges == excepted_result.backwards_edges
    assert result_one.number_of_parts == excepted_result.number_of_parts
    assert result_one.volume == excepted_result.volume
    assert result_one == excepted_result

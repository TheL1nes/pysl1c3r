from pathlib import Path

import pytest
from pydantic import ValidationError

from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
from slicer_engine.schemas.engines.prusa_slicer import PSSLASliceSettings
from tests.test_data.raw_data import STL_FILE_1


@pytest.mark.asyncio
async def test_sla_thread_limit_is_passed_to_prusa(
    ps_sla_slicer: PSSLASlicer, tmp_path: Path
) -> None:
    settings = PSSLASliceSettings(output=tmp_path, threads=2)

    args = await ps_sla_slicer._generate_cli_args(STL_FILE_1, settings=settings)

    assert "--threads=2" in args


@pytest.mark.asyncio
async def test_sla_threads_remain_optional(
    ps_sla_slicer: PSSLASlicer, tmp_path: Path
) -> None:
    args = await ps_sla_slicer._generate_cli_args(
        STL_FILE_1, settings=PSSLASliceSettings(output=tmp_path)
    )

    assert "--threads" not in args


def test_sla_thread_limit_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        PSSLASliceSettings(output=tmp_path, threads=0)

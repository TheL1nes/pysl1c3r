import json

import pytest

from slicer_engine.core import BaseSlicerError
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)


async def test_missing_native_result_is_an_error():
    result = OrcaSlicerRunResult()
    await result._handle_init()
    await result._handle_estimate_finish(0, "")
    with pytest.raises(BaseSlicerError, match="native --estimate"):
        _ = result.estimate_result


async def test_orca_nonzero_exit_without_stderr_is_not_an_estimate():
    result = OrcaSlicerRunResult()
    await result._handle_init()
    await result._handle_estimate_runtime(
        "SLICER_ESTIMATE="
        + json.dumps(
            {
                "material_g": 12.5,
                "material_ml": 10,
                "model_material_g": 10,
                "model_material_ml": 8,
                "support_material_g": 2.5,
                "support_material_ml": 2,
                "estimated_print_time": 90.5,
            }
        )
    )
    with pytest.raises(BaseSlicerError, match="Estimation failed"):
        await result._handle_estimate_finish(156, "")

import json
from datetime import timedelta
from multiprocessing import ProcessError

import pytest
from pydantic import ValidationError

from slicer_engine.core import BaseSlicerError
from slicer_engine.engines.native_estimate import NativeEstimateRunResult
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)
from slicer_engine.engines.prusa_slicer.fdm.slicer_run_result import (
    PSFDMRunResult,
)
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)
from slicer_engine.schemas.engines.dragonfruit import DragonfruitEstimate
from slicer_engine.schemas.engines.estimate import PrintEstimate


@pytest.fixture
def payload():
    return {
        "material_g": 12.5,
        "model_material_g": 10,
        "support_material_g": 2.5,
        "estimated_print_time": 90.5,
    }


@pytest.fixture(
    params=[
        (PrintEstimate, {}),
        (
            DragonfruitEstimate,
            dict(
                layers=10,
                support_count=2,
                support_strategy="columns_v1",
                calculation_time=0.01,
                output_mesh="nil",
            ),
        ),
    ],
    ids=["common", "dragonfruit"],
)
def estimate_schema(request, payload):
    model, extra = request.param
    return model, {**payload, **extra}


class BaseTestEstimate:
    result_class: type[PSFDMRunResult | PSSLARunResult | OrcaSlicerRunResult]

    async def test_reads_estimate_and_preserves_warnings(self, payload):
        runtime = self.result_class()
        result = NativeEstimateRunResult(runtime)
        await result._handle_init()
        await result("[2026-10-29] [thread] [info] repaired mesh")
        await result("SLICER_ESTIMATE=" + json.dumps(payload))
        await result._handle_finish(0, "")
        assert result.estimate_result.model_dump() == {
            **payload,
            "estimated_print_time": timedelta(seconds=90.5),
            "material_ml": None,
            "model_material_ml": None,
            "support_material_ml": None,
        }
        assert "repaired mesh" in "".join(runtime.slicer_run_warnings.values())
        assert runtime.processing_time > 0

    @pytest.mark.parametrize("count", [0, 2])
    async def test_requires_one_result(self, payload, count):
        result = NativeEstimateRunResult(self.result_class())
        await result._handle_init()
        for _ in range(count):
            await result("SLICER_ESTIMATE=" + json.dumps(payload))
        await result._handle_finish(0, "")
        error, message = (
            (ValueError, "multiple results")
            if count
            else (BaseSlicerError, "native --estimate")
        )
        with pytest.raises(error, match=message):
            _ = result.estimate_result

    async def test_nonzero_exit_rejects_even_a_complete_result(self, payload):
        result = NativeEstimateRunResult(self.result_class())
        await result._handle_init()
        await result("SLICER_ESTIMATE=" + json.dumps(payload))
        with pytest.raises((BaseSlicerError, ProcessError)):
            await result._handle_finish(156, "")


class TestPrusaFDMEstimate(BaseTestEstimate):
    result_class = PSFDMRunResult


class TestPrusaSLAEstimate(BaseTestEstimate):
    result_class = PSSLARunResult


class TestOrcaEstimate(BaseTestEstimate):
    result_class = OrcaSlicerRunResult


@pytest.mark.parametrize(
    "field",
    [
        "material_g",
        "model_material_g",
        "support_material_g",
        "estimated_print_time",
    ],
)
def test_weights_and_time_are_required(estimate_schema, field):
    model, payload = estimate_schema
    for invalid in (
        {**payload, field: None},
        {k: v for k, v in payload.items() if k != field},
    ):
        with pytest.raises(ValidationError, match=field):
            model.model_validate(invalid)


def test_volumes_may_be_null(estimate_schema):
    model, payload = estimate_schema
    result = model.model_validate(
        {
            **payload,
            "material_ml": None,
            "model_material_ml": None,
            "support_material_ml": None,
        }
    )
    assert (
        result.material_ml,
        result.model_material_ml,
        result.support_material_ml,
    ) == (None, None, None)

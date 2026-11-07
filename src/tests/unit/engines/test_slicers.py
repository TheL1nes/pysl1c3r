import json
from datetime import timedelta
from multiprocessing import ProcessError
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from slicer_engine import PrusaSlicer
from slicer_engine.core import (
    AllObjectsAreOutsideError,
    BaseSlicerError,
    Export3MFError,
    ModelToSmallError,
    NotExportedResultError,
    OrcaSlicerError,
)
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.native_estimate import NativeEstimateRunResult
from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)
from slicer_engine.engines.prusa_slicer.fdm.slicer_run_result import (
    PSFDMRunResult,
)
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)

__all__ = [
    "payload",
    "result_class",
    "test_invalid_inputs_fail_before_slicing",
    "test_native_errors_keep_status_and_diagnostics",
    "test_nonzero_exit_rejects_even_a_complete_result",
    "test_orca_matches_truncated_filenames",
    "test_project_export_failure_keeps_diagnostics",
    "test_reads_estimate_and_preserves_warnings",
    "test_requires_one_result",
    "test_runtime_messages_keep_warnings_and_export_paths",
    "test_unknown_native_errors_are_not_success",
    "test_volumes_may_be_null",
    "test_weights_and_time_are_required",
]


@pytest.mark.parametrize("result_class", [PSSLARunResult, OrcaSlicerRunResult])
@pytest.mark.parametrize("suffix", ["", " Details follow"])
async def test_native_errors_keep_status_and_diagnostics(result_class, suffix):
    result = result_class()
    await result._handle_init()
    message = AllObjectsAreOutsideError.comment + suffix
    with pytest.raises(AllObjectsAreOutsideError) as error:
        await result._handle_finish(2, message)
    assert error.value.status_code == 2
    assert error.value.detail == message
    assert error.value.slicer_steps


@pytest.mark.parametrize(
    ("result_class", "error_type"),
    [(PSSLARunResult, ProcessError), (OrcaSlicerRunResult, OrcaSlicerError)],
)
async def test_unknown_native_errors_are_not_success(result_class, error_type):
    result = result_class()
    await result._handle_init()
    with pytest.raises(error_type, match="unexpected failure"):
        await result._handle_finish(2, "unexpected failure")
    with pytest.raises(NotExportedResultError):
        if isinstance(result, OrcaSlicerRunResult):
            _ = result.slicing_paths_result
        else:
            _ = result.slicing_path_result


async def test_runtime_messages_keep_warnings_and_export_paths():
    sla = PSSLARunResult()
    await sla._handle_init()
    await sla("Warning: repaired mesh")
    await sla("Warning: open edge")
    assert list(sla.slicer_run_warnings.values()) == [
        "Warning: repaired mesh\nWarning: open edge"
    ]
    orca = OrcaSlicerRunResult()
    await orca._handle_init()
    await orca(
        "[2026-01-01] [thread] [info] rename_file from /tmp/a.tmp to /tmp/plate.gcode successfully"
    )
    assert orca.slicing_paths_result == [Path("/tmp/plate.gcode")]


@pytest.fixture
def payload() -> dict[str, float]:
    return {
        "material_g": 12.5,
        "model_material_g": 10,
        "support_material_g": 2.5,
        "estimated_print_time": 90.5,
    }


@pytest.fixture(params=[PSFDMRunResult, PSSLARunResult, OrcaSlicerRunResult])
def result_class(
    request: pytest.FixtureRequest,
) -> type[PSFDMRunResult | PSSLARunResult | OrcaSlicerRunResult]:
    return request.param


async def test_reads_estimate_and_preserves_warnings(result_class, payload):
    runtime = result_class()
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
async def test_requires_one_result(result_class, payload, count):
    result = NativeEstimateRunResult(result_class())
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


async def test_nonzero_exit_rejects_even_a_complete_result(
    result_class, payload
):
    result = NativeEstimateRunResult(result_class())
    await result._handle_init()
    await result("SLICER_ESTIMATE=" + json.dumps(payload))
    with pytest.raises((BaseSlicerError, ProcessError)):
        await result._handle_finish(156, "")


@pytest.mark.parametrize(
    "field",
    [
        "material_g",
        "model_material_g",
        "support_material_g",
        "estimated_print_time",
    ],
)
def test_weights_and_time_are_required(payload, field):
    for invalid in (
        {**payload, field: None},
        {k: v for k, v in payload.items() if k != field},
    ):
        with pytest.raises(ValidationError, match=field):
            PrintEstimate.model_validate(invalid)


def test_volumes_may_be_null(payload):
    result = PrintEstimate.model_validate(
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


async def test_invalid_inputs_fail_before_slicing(
    engine, tmp_path, monkeypatch
):
    with pytest.raises(ValueError, match="Not provide files"):
        await engine.slice()
    with pytest.raises(FileExistsError, match="Not allowed"):
        await engine.slice(tmp_path / "model.txt")
    with pytest.raises(FileExistsError, match="Not exists"):
        await engine.slice(tmp_path / "missing.stl")
    model = tmp_path / "tiny.stl"
    model.touch()
    component = (
        engine._ps_slicer
        if isinstance(engine, PrusaSlicer)
        else engine._orca_slicer_slicer
    )
    assert isinstance(component, BaseSlicer)
    monkeypatch.setattr(
        component._model_validator.model_info,
        "info",
        AsyncMock(
            return_value=[SimpleNamespace(volume=0.01, filename=model.name)]
        ),
    )
    with pytest.raises(ModelToSmallError, match="small"):
        await engine.slice(model)


async def test_project_export_failure_keeps_diagnostics(
    engine, tmp_path, monkeypatch
):
    module = (
        "prusa_slicer.common"
        if isinstance(engine, PrusaSlicer)
        else "orca_slicer"
    )
    monkeypatch.setattr(
        f"slicer_engine.engines.{module}.project_exporter.run_exec",
        AsyncMock(return_value=(2, "", "export failed")),
    )
    model = tmp_path / "model.stl"
    model.touch()
    with pytest.raises(Export3MFError) as error:
        await engine.export_project(
            model, output_file_path=tmp_path / "out.3mf"
        )
    assert error.value.status_code == 2
    assert error.value.detail == "export failed"


@pytest.mark.parametrize(
    ("label", "multiple", "expected"),
    [
        ("model.st", True, "model.stl"),
        ("unknown", True, None),
        ("renamed", False, "model.stl"),
    ],
)
async def test_orca_matches_truncated_filenames(
    label, multiple, expected, tmp_path, monkeypatch
):
    files = [tmp_path / "model.stl"]
    if multiple:
        files.append(tmp_path / "second.stl")
    for file in files:
        file.touch()
    stdout = f"""repair warning
[{label}]
size_x = 1.0
size_y = 1.0
size_z = 1.0
min_x = 0.0
min_y = 0.0
min_z = 0.0
max_x = 1.0
max_y = 1.0
max_z = 1.0
number_of_facets = 12
manifold = yes
number_of_parts = 1
volume = 1.0
"""
    monkeypatch.setattr(
        "slicer_engine.engines.orca_slicer.model_info.run_exec",
        AsyncMock(return_value=(0, stdout, "")),
    )
    reader = OrcaSlicerModelInfo(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            slicer_path=Path("/bin/true")
        )
    )
    if expected is None:
        with pytest.raises(ValueError, match="not found"):
            await reader.info(*files)
    else:
        (info,) = await reader.info(*files)
        assert info.file_path == tmp_path / expected
        assert info.volume == 1
        assert info.warnings == "repair warning"

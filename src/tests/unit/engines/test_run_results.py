from multiprocessing import ProcessError
from pathlib import Path

import pytest

from slicer_engine.core import (
    AllObjectsAreOutsideError,
    NotExportedResultError,
    OrcaSlicerError,
)
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)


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


async def test_duplicate_estimates_are_rejected():
    result = OrcaSlicerRunResult()
    for _ in range(2):
        await result._handle_estimate_runtime(
            'SLICER_ESTIMATE={"material_ml": 1}'
        )
    with pytest.raises(ValueError, match="multiple results"):
        _ = result.estimate_result

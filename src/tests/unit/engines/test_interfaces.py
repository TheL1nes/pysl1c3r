import pytest

from slicer_engine.engines.base.engine import ISlicerEngine
from slicer_engine.engines.base.model_info import BaseModelInfo, IModelInfo
from slicer_engine.engines.base.model_validator import (
    BaseModelValidator,
    IModelValidator,
)
from slicer_engine.engines.base.project_exporter import (
    BaseProjectExporter,
    IProjectExporter,
)
from slicer_engine.engines.base.slicer_run_result import IRunResult
from slicer_engine.engines.prusa_slicer.common.slicer_run_result import (
    BasePSRunResult,
)


@pytest.mark.parametrize(
    ("interface", "method", "arguments"),
    [
        (ISlicerEngine, "slice", {}),
        (ISlicerEngine, "estimate", {}),
        (ISlicerEngine, "info", {}),
        (ISlicerEngine, "export_project", {"output_file_path": None}),
        (IModelInfo, "info", {}),
        (BaseModelInfo, "info", {}),
        (IModelValidator, "validate", {}),
        (BaseModelValidator, "validate", {}),
        (IProjectExporter, "export", {"output_file_path": None}),
        (BaseProjectExporter, "export", {"output_file_path": None}),
        (IRunResult, "_handle_init", {}),
        (IRunResult, "_handle_runtime", {"line": ""}),
        (IRunResult, "_handle_finish", {"status_code": 0}),
        (BasePSRunResult, "_handle_runtime", {"line": ""}),
    ],
)
async def test_interfaces_require_an_implementation(
    interface, method, arguments
):
    with pytest.raises(TypeError, match="abstract"):
        interface()
    with pytest.raises(NotImplementedError):
        await getattr(interface, method)(None, **arguments)

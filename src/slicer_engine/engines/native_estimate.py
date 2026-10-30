from slicer_engine.core import BaseSlicerError
from slicer_engine.engines.base import IRunResult
from slicer_engine.schemas.engines.estimate import PrintEstimate

__all__ = ["NativeEstimateRunResult"]


class NativeEstimateRunResult(IRunResult):
    def __init__(self, run_result: IRunResult):
        self._run_result = run_result
        self._payloads: list[str] = []

    @property
    def estimate_result(self) -> PrintEstimate:
        if not self._payloads:
            raise BaseSlicerError(
                None,
                "No estimate returned; the slicer must support the native --estimate command",
                [],
                {},
            )
        if len(self._payloads) != 1:
            raise ValueError("Native estimator returned multiple results")
        return PrintEstimate.model_validate_json(self._payloads[0])

    async def _handle_init(self):
        await self._run_result._handle_init()

    async def _handle_runtime(self, line: str):
        if line.startswith("SLICER_ESTIMATE="):
            self._payloads.append(line.removeprefix("SLICER_ESTIMATE="))
        else:
            await self._run_result(line)

    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        await self._run_result._handle_finish(status_code, stderr)
        if status_code != 0:
            raise BaseSlicerError(
                status_code, stderr or "Estimation failed", [], {}
            )

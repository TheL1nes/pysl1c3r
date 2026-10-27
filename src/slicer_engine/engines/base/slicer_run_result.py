from abc import ABC, abstractmethod

from slicer_engine.core import BaseSlicerError
from slicer_engine.schemas.engines.estimate import PrintEstimate

__all__ = ["BaseRunResult", "IRunResult"]


class IRunResult(ABC):
    @abstractmethod
    async def _handle_init(self):
        raise NotImplementedError()

    async def __call__(self, line: str):
        return await self._handle_runtime(line)

    @abstractmethod
    async def _handle_runtime(self, line: str):
        raise NotImplementedError()

    @abstractmethod
    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        raise NotImplementedError()


class BaseRunResult(IRunResult, ABC):
    def __init__(self) -> None:
        super().__init__()
        self._start_time = 0.0
        self._finish_time = 0.0
        self._estimate_payloads: list[str] = []

    @property
    def estimate_result(self) -> PrintEstimate:
        if not self._estimate_payloads:
            raise BaseSlicerError(
                None,
                "No estimate returned; the slicer must support the native --estimate command",
                [],
                {},
            )
        if len(self._estimate_payloads) != 1:
            raise ValueError("Native estimator returned multiple results")
        return PrintEstimate.model_validate_json(self._estimate_payloads[0])

    async def _handle_estimate_runtime(self, line: str):
        if line.startswith("SLICER_ESTIMATE="):
            self._estimate_payloads.append(
                line.removeprefix("SLICER_ESTIMATE=")
            )
        else:
            await self._handle_runtime(line)

    async def _handle_estimate_finish(
        self, status_code: int, stderr: str | None = None
    ):
        await self._handle_finish(status_code, stderr)
        if status_code != 0:
            raise BaseSlicerError(
                status_code, stderr or "Estimation failed", [], {}
            )

    @property
    def processing_time(self) -> float:
        """Processing time in seconds"""
        return self._finish_time - self._start_time

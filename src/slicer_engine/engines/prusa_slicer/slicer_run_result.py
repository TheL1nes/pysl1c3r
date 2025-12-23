import time
from abc import ABC, abstractmethod
from enum import Enum
from multiprocessing import ProcessError
from pathlib import Path
from typing import Generic, TypeVar

from slicer_engine.core import (
    MAP_PRUSA_SLICER_ERROR,
    NotExportedResultError,
)
from slicer_engine.engines.base import BaseRunResult

__all__ = ["BasePSRunResult"]

SlicerSteps = TypeVar("SlicerSteps", bound=Enum)


class BasePSRunResult(Generic[SlicerSteps], BaseRunResult, ABC):  # noqa: UP046
    def __init__(self) -> None:
        super().__init__()
        self._ps_slicer_steps: list[SlicerSteps] = []
        self._ps_slicer_run_warnings: dict[SlicerSteps, str] = {}
        self._ps_slicing_path_result: Path | None = None

    @property
    def slicer_run_steps(self):
        return self._ps_slicer_steps

    @property
    def slicer_run_warnings(self):
        return self._ps_slicer_run_warnings

    @property
    def slicing_path_result(self) -> Path:
        if self._ps_slicing_path_result is None:
            raise NotExportedResultError(
                None,
                None,
                [x.name for x in self._ps_slicer_steps],
                self.slicer_run_warnings,
            )
        return self._ps_slicing_path_result

    async def _handle_init(self):
        self._start_time = time.perf_counter()

    @abstractmethod
    async def _handle_runtime(self, line: str):
        raise NotImplementedError

    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        self._finish_time = time.perf_counter()
        if stderr and (error := MAP_PRUSA_SLICER_ERROR.get(stderr or "")):
            raise error(
                status_code,
                stderr or "",
                [x.name for x in self._ps_slicer_steps],
                self.slicer_run_warnings,
            )
        elif stderr and (
            errors := [
                v
                for k, v in MAP_PRUSA_SLICER_ERROR.items()
                if stderr.startswith(k)
            ]
        ):
            raise errors[0](
                status_code,
                stderr or "",
                [x.name for x in self._ps_slicer_steps],
                self.slicer_run_warnings,
            )
        elif status_code != 0 or stderr:
            raise ProcessError(
                f"Exception from Prusa Slicer ({status_code=}) ({[x.name for x in self._ps_slicer_steps]}): {stderr}"
            )

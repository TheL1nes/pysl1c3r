import re
import time
from multiprocessing import ProcessError
from pathlib import Path

from slicer_engine.core import (
    MAP_ID_TO_PRUSA_SLICER_FDM_STATUS,
    PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO,
    REGEX_PRUSA_SLICER_STATUS_CODE,
    PrusaSlicerFDMStatusEnum,
)
from slicer_engine.engines.base import BaseRunResult

__all__ = ["PSFDMRunResult"]


class PSFDMRunResult(BaseRunResult):
    def __init__(self) -> None:
        super().__init__()
        self._ps_slicer_steps: list[PrusaSlicerFDMStatusEnum] = []
        self._ps_slicer_run_warnings: dict[PrusaSlicerFDMStatusEnum, str] = {}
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
            raise ValueError("Prusa Slicer does not exported result")
        return self._ps_slicing_path_result

    async def _handle_init(self):
        self._start_time = time.perf_counter()
        self._ps_slicer_steps.append(PrusaSlicerFDMStatusEnum.SLICING_STARTED)

    async def _handle_runtime(self, line: str):
        first_two_chars = re.findall(REGEX_PRUSA_SLICER_STATUS_CODE, line)
        if first_two_chars and (
            found_status := MAP_ID_TO_PRUSA_SLICER_FDM_STATUS.get(
                int(first_two_chars[0][0])
            )
        ):
            self._ps_slicer_steps.append(found_status)
        elif PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO in line:
            self._ps_slicing_path_result = Path(
                line.removeprefix(
                    PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO
                ).strip()
            )
            self._ps_slicer_steps.append(
                PrusaSlicerFDMStatusEnum.SLICING_RESULT_EXPORTED
            )
        elif line:
            latest_status = self._ps_slicer_steps[-1]
            if self._ps_slicer_run_warnings.get(latest_status) is None:
                self._ps_slicer_run_warnings[latest_status] = ""
            self._ps_slicer_run_warnings[latest_status] += f"\n{line}"
            self._ps_slicer_run_warnings[latest_status] = (
                self._ps_slicer_run_warnings[latest_status].strip()
            )

    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        self._finish_time = time.perf_counter()
        if status_code != 0:
            raise ProcessError(
                f"Exception from Prusa Slicer ({status_code=}) ({[x.name for x in self._ps_slicer_steps]}): {stderr}"
            )

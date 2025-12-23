import re
from pathlib import Path

from slicer_engine.core import (
    MAP_ID_TO_PRUSA_SLICER_FDM_STATUS,
    PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO,
    REGEX_PRUSA_SLICER_STATUS_CODE,
    PrusaSlicerFDMStatusEnum,
)
from slicer_engine.engines.prusa_slicer.slicer_run_result import BasePSRunResult

__all__ = ["PSFDMRunResult"]


class PSFDMRunResult(BasePSRunResult[PrusaSlicerFDMStatusEnum]):
    async def _handle_init(self):
        await super()._handle_init()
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

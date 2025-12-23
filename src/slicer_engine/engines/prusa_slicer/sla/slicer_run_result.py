import re
from pathlib import Path

from slicer_engine.core import (
    MAP_ID_TO_PRUSA_SLICER_SLA_STATUS,
    PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO,
    REGEX_PRUSA_SLICER_SLA_STATUS_CODE,
    PrusaSlicerSLAStatusEnum,
)
from slicer_engine.engines.prusa_slicer.slicer_run_result import BasePSRunResult

__all__ = ["PSSLARunResult"]


class PSSLARunResult(BasePSRunResult[PrusaSlicerSLAStatusEnum]):
    async def _handle_init(self):
        await super()._handle_init()
        self._ps_slicer_steps.append(PrusaSlicerSLAStatusEnum.SLICING_STARTED)

    async def _handle_runtime(self, line: str):
        procent_and_msg = re.findall(REGEX_PRUSA_SLICER_SLA_STATUS_CODE, line)
        if procent_and_msg and (
            found_status := MAP_ID_TO_PRUSA_SLICER_SLA_STATUS.get(
                (procent_and_msg[0][1], int(procent_and_msg[0][0]))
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
                PrusaSlicerSLAStatusEnum.SLICING_RESULT_EXPORTED
            )
        elif line:
            latest_status = self._ps_slicer_steps[-1]
            if self._ps_slicer_run_warnings.get(latest_status) is None:
                self._ps_slicer_run_warnings[latest_status] = ""
            self._ps_slicer_run_warnings[latest_status] += f"\n{line}"
            self._ps_slicer_run_warnings[latest_status] = (
                self._ps_slicer_run_warnings[latest_status].strip()
            )

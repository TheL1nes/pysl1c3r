import re
import time
from pathlib import Path

from slicer_engine.core import (
    MAP_ORCA_SLICER_ERROR,
    BaseSlicerError,
    NotExportedResultError,
    OrcaSlicerError,
    OrcaSlicerExitStatus,
    OrcaSlicerFDMRunStatusEnum,
)
from slicer_engine.core.consts import (
    MAP_ORCA_SLICER_COMMENT_TO_STATUS,
    REGEX_ORCA_SLICER_EXPORTED_GCODE,
    REGEX_ORCA_SLICER_LOG_INFO,
)
from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.engines.base import BaseRunResult

__all__ = ["OrcaSlicerRunResult"]


class OrcaSlicerRunResult(BaseRunResult):
    def __init__(self) -> None:
        super().__init__()
        self._slicer_steps: list[OrcaSlicerFDMRunStatusEnum] = []
        self._slicer_run_warnings: dict[OrcaSlicerFDMRunStatusEnum, str] = {}
        self._slicing_paths_result: list[Path] = []

    @property
    def slicer_run_steps(self):
        return self._slicer_steps

    @property
    def slicer_run_warnings(self):
        return self._slicer_run_warnings

    @property
    def slicing_paths_result(self) -> list[Path]:
        if not self._slicing_paths_result:
            raise NotExportedResultError(
                None,
                None,
                [x.name for x in self._slicer_steps],
                self.slicer_run_warnings,
            )
        return self._slicing_paths_result

    @property
    def exported_gcode_paths(self) -> list[Path]:
        return list(self._slicing_paths_result)

    async def _handle_init(self):
        self._start_time = time.perf_counter()
        self._slicer_steps.append(OrcaSlicerFDMRunStatusEnum.PROCESS_STARTED)

    async def _handle_runtime(self, line: str):
        if not line or (
            not (parsed_line := re.findall(REGEX_ORCA_SLICER_LOG_INFO, line))
        ):
            return
        _, _, _, msg = parsed_line[0]
        for comment, status in MAP_ORCA_SLICER_COMMENT_TO_STATUS.items():
            if msg.startswith(comment):
                self._slicer_steps.append(status)
                return
        if exported_gcode := re.findall(REGEX_ORCA_SLICER_EXPORTED_GCODE, msg):
            self._slicing_paths_result.append(Path(exported_gcode[0][-1]))
        else:
            self._record_warning(line)

    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        self._finish_time = time.perf_counter()
        exit_status = get_orca_slicer_config().exit_status(status_code)

        if stderr:
            raise self._error_for(stderr)(
                status_code,
                self._failure_detail(exit_status, stderr),
                [x.name for x in self._slicer_steps],
                self.slicer_run_warnings,
            )
        if exit_status.is_success:
            return
        if not self._slicing_paths_result:
            raise OrcaSlicerError(
                status_code,
                self._failure_detail(exit_status, None),
                [x.name for x in self._slicer_steps],
                self.slicer_run_warnings,
            )
        self._record_warning(str(exit_status))

    @staticmethod
    def _error_for(stderr: str) -> type[BaseSlicerError]:
        """Upstream prints validation messages raw, so match on their prefix."""
        return next(
            (
                error
                for message, error in MAP_ORCA_SLICER_ERROR.items()
                if stderr.startswith(message)
            ),
            OrcaSlicerError,
        )

    @staticmethod
    def _failure_detail(
        exit_status: OrcaSlicerExitStatus, stderr: str | None
    ) -> str:
        reported = [stderr.strip()] if stderr and stderr.strip() else []
        return " | ".join([*reported, str(exit_status)])

    def _record_warning(self, message: str) -> None:
        step = self._slicer_steps[-1]
        previous = self._slicer_run_warnings.get(step, "")
        self._slicer_run_warnings[step] = f"{previous}\n{message}".strip()

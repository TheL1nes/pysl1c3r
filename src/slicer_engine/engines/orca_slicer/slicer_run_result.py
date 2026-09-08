import re
import time
from pathlib import Path

from slicer_engine.core import (
    MAP_PRUSA_SLICER_ERROR,
    NotExportedResultError,
    OrcaSlicerError,
    OrcaSlicerFDMRunStatusEnum,
)
from slicer_engine.core.consts import (
    MAP_ORCA_SLICER_COMMENT_TO_STATUS,
    REGEX_ORCA_SLICER_EXPORTED_GCODE,
    REGEX_ORCA_SLICER_LOG_INFO,
)
from slicer_engine.engines.base import BaseRunResult

__all__ = ["OrcaSlicerRunResult"]


class OrcaSlicerRunResult(BaseRunResult):
    def __init__(self) -> None:
        super().__init__()
        self._slicer_steps: list[OrcaSlicerFDMRunStatusEnum] = []
        self._slicer_run_warnings: dict[OrcaSlicerFDMRunStatusEnum, str] = {}
        self._slicing_paths_result: list[Path] = []
        self._output_snapshot: dict[Path, tuple[int, int, int, int]] = {}

    @staticmethod
    def _snapshot_outputs(
        output_dir: Path,
    ) -> dict[Path, tuple[int, int, int, int]]:
        return {
            path.resolve(): (
                stat.st_ino,
                stat.st_size,
                stat.st_mtime_ns,
                stat.st_ctime_ns,
            )
            for path in output_dir.rglob("*.gcode")
            if path.is_file() and not path.is_symlink()
            for stat in (path.stat(),)
        }

    def snapshot_outputs(self, output_dir: Path) -> None:
        """Keep unrelated/previous outputs without accepting them as this run."""
        self._output_snapshot = self._snapshot_outputs(output_dir)

    def collect_outputs(self, output_dir: Path) -> None:
        # Orca versions differ in export log wording. Inspect only files written
        # during this invocation, rather than deleting the caller's directory.
        current = self._snapshot_outputs(output_dir)
        self._slicing_paths_result = sorted(
            path
            for path, signature in current.items()
            if self._output_snapshot.get(path) != signature
        )
        if self._slicing_paths_result and (
            OrcaSlicerFDMRunStatusEnum.SLICING_RESULT_EXPORTED
            not in self._slicer_steps
        ):
            self._slicer_steps.append(
                OrcaSlicerFDMRunStatusEnum.SLICING_RESULT_EXPORTED
            )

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
                break
        else:
            if exported_gcode := re.findall(
                REGEX_ORCA_SLICER_EXPORTED_GCODE, msg
            ):
                self._slicing_paths_result.append(Path(exported_gcode[0][-1]))
            else:
                latest_status = self._slicer_steps[-1]
                if self._slicer_run_warnings.get(latest_status) is None:
                    self._slicer_run_warnings[latest_status] = ""
                self._slicer_run_warnings[latest_status] += f"\n{line}"
                self._slicer_run_warnings[latest_status] = (
                    self._slicer_run_warnings[latest_status].strip()
                )

    async def _handle_finish(self, status_code: int, stderr: str | None = None):
        self._finish_time = time.perf_counter()
        if stderr and (error := MAP_PRUSA_SLICER_ERROR.get(stderr or "")):
            raise error(
                status_code,
                stderr or "",
                [x.name for x in self._slicer_steps],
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
                [x.name for x in self._slicer_steps],
                self.slicer_run_warnings,
            )
        # OrcaSlicer returns non-zero status codes for warnings (e.g., 156).
        # When status is non-zero but stderr is empty and there are no results,
        # the model simply couldn't be placed (e.g., too large for build plate).
        # Only raise on explicit error output in stderr.
        elif stderr:
            raise OrcaSlicerError(
                status_code,
                stderr,
                [x.name for x in self._slicer_steps],
                self.slicer_run_warnings,
            )

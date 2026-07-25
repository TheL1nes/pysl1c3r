"""Exit statuses are interpreted using the table extracted from Utils.hpp.

OrcaSlicer's ``main()`` returns the negative ``CLI_*`` constants, but a process
exit status only carries its low byte, so callers observe ``256 + code``. The
status 156 was previously assumed to be a warning; it is ``CLI_SLICING_ERROR``.
"""

import pytest

from slicer_engine.core.exceptions.common import BaseSlicerError
from slicer_engine.core.exceptions.orca_slicer import (
    BuildVolumeExceededError,
    LayerHeightExceedsNozzleError,
    NoExtrusionsError,
    OrcaSlicerError,
)
from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)


class TestExitStatusDecoding:
    @pytest.mark.parametrize(
        ("status", "code", "name"),
        [
            (0, 0, "CLI_SUCCESS"),
            (156, -100, "CLI_SLICING_ERROR"),
            (205, -51, "CLI_VALIDATE_ERROR"),
            (254, -2, "CLI_INVALID_PARAMS"),
            (251, -5, "CLI_CONFIG_FILE_ERROR"),
        ],
    )
    def test_truncated_status_maps_to_upstream_code(
        self, status: int, code: int, name: str
    ) -> None:
        # when
        result = get_orca_slicer_config().exit_status(status)

        # then
        assert result.code == code
        assert result.name == name

    def test_success_is_recognised(self) -> None:
        # given
        config_def = get_orca_slicer_config()

        # then
        assert config_def.exit_status(0).is_success is True
        assert config_def.exit_status(156).is_success is False

    def test_messages_come_from_upstream(self) -> None:
        # given
        config_def = get_orca_slicer_config()

        # when
        result = get_orca_slicer_config().exit_status(156)

        # then
        assert result.message == config_def.exit_code_messages[-100]

    def test_statuses_below_128_are_left_alone(self) -> None:
        # given
        config_def = get_orca_slicer_config()

        # then
        assert config_def.exit_status(1).code == 1


class TestRunResultFailureHandling:
    async def _finish(
        self, status: int, stderr: str | None, gcode: list[str] | None = None
    ) -> OrcaSlicerRunResult:
        run_result = OrcaSlicerRunResult()
        await run_result._handle_init()
        for path in gcode or []:
            run_result._slicing_paths_result.append(path)  # type: ignore[arg-type]
        await run_result._handle_finish(status, stderr)
        return run_result

    async def test_success_does_not_raise(self) -> None:
        # when / then
        await self._finish(0, None)

    async def test_non_zero_status_without_stderr_raises(self) -> None:
        """The previous behaviour swallowed this as "just a warning"."""
        # when / then
        with pytest.raises(OrcaSlicerError, match="CLI_SLICING_ERROR"):
            await self._finish(156, None)

    @pytest.mark.parametrize(
        ("stderr", "expected"),
        [
            ("No extrusions under current settings.", NoExtrusionsError),
            (
                "Layer height cannot exceed nozzle diameter.",
                LayerHeightExceedsNozzleError,
            ),
            (
                "The object cube.stl exceeds the maximum build volume height.",
                BuildVolumeExceededError,
            ),
        ],
    )
    async def test_upstream_messages_map_to_typed_errors(
        self, stderr: str, expected: type[BaseSlicerError]
    ) -> None:
        # when / then
        with pytest.raises(expected):
            await self._finish(205, stderr)

    async def test_unrecognised_stderr_falls_back_to_generic_error(
        self,
    ) -> None:
        # when / then
        with pytest.raises(OrcaSlicerError):
            await self._finish(254, "something entirely new")

    async def test_failure_detail_includes_the_decoded_status(self) -> None:
        # when
        with pytest.raises(OrcaSlicerError) as caught:
            await self._finish(254, None)

        # then
        assert "CLI_INVALID_PARAMS" in str(caught.value.detail)

    async def test_exported_gcode_survives_a_late_failure(self) -> None:
        """A plate may fail after another has already been written.

        Discarding the usable output would be worse than reporting the reason
        alongside it.
        """
        # when
        run_result = await self._finish(156, None, gcode=["plate_1.gcode"])

        # then
        assert run_result.exported_gcode_paths == ["plate_1.gcode"]
        assert "CLI_SLICING_ERROR" in "".join(
            run_result.slicer_run_warnings.values()
        )

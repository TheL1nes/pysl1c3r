from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from slicer_engine.core import OrcaSlicerError, OrcaSlicerFDMRunStatusEnum
from slicer_engine.engines.orca_slicer import slicer as slicer_module
from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.engines.orca_slicer.model_validator import (
    OrcaSlicerModelValidator,
)
from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)


def test_discovery_ignores_previous_outputs_and_keeps_unrelated_files(
    tmp_path: Path,
) -> None:
    previous = tmp_path / "previous.gcode"
    previous.write_text("previous run")
    unrelated = tmp_path / "model.stl"
    unrelated.write_text("model")
    run = OrcaSlicerRunResult()
    run.snapshot_outputs(tmp_path)
    for name in ("plate_2.gcode", "plate_1.gcode"):
        (tmp_path / name).write_text("new run")
    run.collect_outputs(tmp_path)
    assert run.slicing_paths_result == [
        tmp_path / "plate_1.gcode",
        tmp_path / "plate_2.gcode",
    ]
    assert run.slicer_run_steps == [
        OrcaSlicerFDMRunStatusEnum.SLICING_RESULT_EXPORTED
    ]
    run.collect_outputs(tmp_path)
    assert len(run.slicer_run_steps) == 1
    assert previous.read_text() == "previous run"
    assert unrelated.read_text() == "model"


def test_overwritten_output_is_current_but_symlink_is_not(
    tmp_path: Path,
) -> None:
    output = tmp_path / "plate.gcode"
    output.write_text("old")
    run = OrcaSlicerRunResult()
    run.snapshot_outputs(tmp_path)
    output.write_text("replacement result")
    (tmp_path / "linked.gcode").symlink_to(output)
    run.collect_outputs(tmp_path)
    assert run.slicing_paths_result == [output]


def test_unchanged_output_does_not_turn_empty_run_into_success(
    tmp_path: Path,
) -> None:
    (tmp_path / "old.gcode").touch()
    run = OrcaSlicerRunResult()
    run.snapshot_outputs(tmp_path)
    run.collect_outputs(tmp_path)
    assert not run.slicer_run_steps
    assert not run._slicing_paths_result


@pytest.mark.asyncio
@pytest.mark.parametrize("write_output", [False, True])
@pytest.mark.parametrize("relative_output", [False, True])
async def test_slice_discovers_unlogged_output_and_still_validates_result(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    write_output: bool,
    relative_output: bool,
) -> None:
    executable = tmp_path / "orca"
    executable.touch()
    settings = OrcaSlicerBBLSlicerSettings(
        slicer_path=executable,
        outputdir=Path(".") if relative_output else tmp_path,
    )
    model_info = OrcaSlicerModelInfo(slicer_settings=settings)
    validator = OrcaSlicerModelValidator(
        slicer_settings=settings, model_info=model_info
    )
    slicer = OrcaSlicerSlicer(
        slicer_settings=settings, model_validator=validator
    )
    output = tmp_path / "plate.gcode"
    (tmp_path / "stale.gcode").write_text("not from this run")

    @asynccontextmanager
    async def arguments(
        *_args: object, **_kwargs: object
    ) -> AsyncIterator[tuple[list[str], str]]:
        yield ["--outputdir", str(tmp_path)], str(tmp_path)

    def run_process(*_args: object, **_kwargs: object) -> None:
        if write_output:
            output.write_text("new invalid result")

    process = AsyncMock(side_effect=run_process)
    parser = AsyncMock(
        return_value={
            "total_estimated_time": "1h 0m 0s",
            "model_printing_time": "55m 0s",
            "estimated_first_layer_printing_time_normal_mode": "2m 0s",
            "filament_used_cm3": 3.0,
            "filament_used_mm": 120.0,
            "filament_used_g": 9.5,
            "filament_cost_value": 0.25,
        }
    )
    monkeypatch.setattr(slicer, "_generate_cli_args", arguments)
    monkeypatch.setattr(slicer_module, "monitor_process", process)
    monkeypatch.setattr(
        slicer_module,
        "get_orca_slicer_toml_slicer_infomation_from_gcode",
        parser,
    )
    if write_output:
        with pytest.raises(ValidationError):
            await slicer._slice()
        parser.assert_awaited_once_with(output)
    else:
        result = await slicer._slice()
        assert result.plates == []
        assert (
            OrcaSlicerFDMRunStatusEnum.SLICING_RESULT_EXPORTED
            not in result.slicer_run_steps
        )
        parser.assert_not_awaited()
    process.assert_awaited_once()


@pytest.mark.asyncio
async def test_explicit_slicer_error_cannot_be_recovered() -> None:
    run = OrcaSlicerRunResult()
    with pytest.raises(OrcaSlicerError):
        await run._handle_finish(1, "unrecognized fatal error")


def test_nested_exports_are_preserved_without_following_directory_symlinks(
    tmp_path: Path,
) -> None:
    output_dir = tmp_path / "output"
    nested = output_dir / "plate_1"
    nested.mkdir(parents=True)
    stale = nested / "stale.gcode"
    stale.write_text("previous")
    outside = tmp_path / "outside"
    outside.mkdir()
    (output_dir / "linked").symlink_to(outside, target_is_directory=True)
    run = OrcaSlicerRunResult()
    run.snapshot_outputs(output_dir)
    exported = nested / "new.gcode"
    exported.write_text("new")
    (outside / "unrelated.gcode").write_text("not an output")
    run._slicing_paths_result.append(exported)
    run.collect_outputs(output_dir)
    assert run.slicing_paths_result == [exported]

from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

import aiofiles

from slicer_engine.core.consts.orca_slicer import ORCA_SLICER_DATADIR_PATH
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.native_estimate import NativeEstimateRunResult
from slicer_engine.engines.orca_slicer.slice_files import (
    generate_orca_slicer_slice_files,
)
from slicer_engine.engines.orca_slicer.slicer_run_result import (
    OrcaSlicerRunResult,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    ActionsOptions,
    InputOptions,
    OrcaSlicerSlicePlateResult,
    OrcaSlicerSlicerResult,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
    OrcaSliceSliceResultSettings,
    OtherOptions,
)
from slicer_engine.utils import (
    generate_cli_args_for_slicer,
)
from slicer_engine.utils.orca_slicer import (
    get_orca_slicer_toml_slicer_infomation_from_gcode,
)
from slicer_engine.utils.processes import monitor_process

from .model_validator import (
    OrcaSlicerModelValidator,
)

__all__ = ["OrcaSlicerSlicer"]


class OrcaSlicerSlicer(
    BaseSlicer[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        OrcaSlicerSlicerResult,
        OrcaSlicerModelValidator,
    ]
):
    @asynccontextmanager
    async def _generate_cli_args(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
        estimate: bool = False,
    ):
        _settings = (
            settings.model_copy(
                update={
                    name: getattr(self.slicer_settings, name)
                    for name in ("printer", "process", "filaments")
                    if getattr(settings, name) is None
                }
            )
            if settings is not None
            else self.slicer_settings
        )
        async with aiofiles.tempfile.TemporaryDirectory() as tmpdir:
            outputdir = (
                Path(tmpdir)
                if estimate
                else (
                    (settings.outputdir if settings else None)
                    or self.slicer_settings.outputdir
                    or Path(tmpdir)
                )
            )
            async with generate_orca_slicer_slice_files(_settings) as (
                printer_file,
                process_file,
                *filament_files,
            ):
                yield (
                    generate_cli_args_for_slicer(
                        ActionsOptions(estimate=True)
                        if estimate
                        else ActionsOptions(slice=0),
                        *files,
                        OtherOptions(
                            datadir=Path(
                                ORCA_SLICER_DATADIR_PATH,
                            ),
                            allow_newer_file=True,
                            debug=3,
                        ),
                        InputOptions(
                            outputdir=outputdir,
                            load_filaments=(
                                (
                                    [x for x in filament_files if x is not None]
                                    or None
                                )
                                if filament_files
                                else None
                            ),
                            load_settings=(
                                [
                                    f
                                    for f in [printer_file, process_file]
                                    if f is not None
                                ]
                                or None
                            ),
                        ),
                        *(
                            x
                            for x in (
                                (
                                    (
                                        settings.transform_options
                                        if settings
                                        else None
                                    )
                                    or self.slicer_settings.transform_options
                                ),
                            )
                            if x is not None
                        ),
                    ),
                    tmpdir,
                )

    async def estimate(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> PrintEstimate:
        files, settings = await self._before_slice(*files, settings=settings)
        async with self._generate_cli_args(
            *files, settings=settings, estimate=True
        ) as (cli_args, cwd):
            result = NativeEstimateRunResult(OrcaSlicerRunResult())
            await monitor_process(
                self.slicer_settings.slicer_path,
                *cli_args,
                handle_init_process=result._handle_init,
                handle_readline=result._handle_runtime,
                handle_finish_process=result._handle_finish,
                cwd=cwd,
            )
        return result.estimate_result

    async def _slice(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> OrcaSlicerSlicerResult:
        plates: list[OrcaSlicerSlicePlateResult] = []
        async with self._generate_cli_args(*files, settings=settings) as (
            cli_args,
            cwd,
        ):
            run_result = OrcaSlicerRunResult()
            await monitor_process(
                self.slicer_settings.slicer_path,
                *cli_args,
                handle_init_process=run_result._handle_init,
                handle_readline=run_result._handle_runtime,
                handle_finish_process=run_result._handle_finish,
                cwd=cwd,
            )
            for p in run_result._slicing_paths_result:
                toml_data = (
                    await get_orca_slicer_toml_slicer_infomation_from_gcode(p)
                )
                plates.append(
                    OrcaSlicerSlicePlateResult(
                        gcode_path=p,
                        estimated_time=toml_data["total_estimated_time"],
                        model_printing_time=toml_data["model_printing_time"],
                        estimated_first_layer_printing_time_normal_mode=toml_data[
                            "estimated_first_layer_printing_time_normal_mode"
                        ],
                        filament_used_cm3=toml_data["filament_used_cm3"],
                        filament_used_mm=toml_data["filament_used_mm"],
                        filament_used_g=toml_data["filament_used_g"],
                        filament_cost_value=toml_data["filament_cost_value"],
                        slice_settings=OrcaSliceSliceResultSettings.model_validate(
                            toml_data
                        ),
                    )
                )

        return OrcaSlicerSlicerResult(
            plates=plates,
            slicer_run_steps=run_result.slicer_run_steps,
            slicer_run_warnings=run_result.slicer_run_warnings,
            slice_time=timedelta(seconds=run_result.processing_time),
        )

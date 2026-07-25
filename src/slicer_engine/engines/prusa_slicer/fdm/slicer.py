from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir

from slicer_engine.core import (
    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
)
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
    InputOptions,
    OtherOptions,
    PSFDMSliceResult,
    PSFDMSliceResultSettings,
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
)
from slicer_engine.utils import (
    generate_cli_args_for_slicer,
    get_toml_slicer_infomation_from_gcode,
    monitor_process,
)

from .model_validator import (
    PSFDMModelValidator,
)
from .slicer_run_result import PSFDMRunResult

__all__ = ["PSFDMSlicer"]


class PSFDMSlicer(
    BaseSlicer[
        PSFDMSlicerSettings,
        PSFDMSliceSettings,
        PSFDMSliceResult,
        PSFDMModelValidator,
    ]
):
    async def _get_settings(
        self, settings: PSFDMSliceSettings | None
    ) -> PSFDMSliceSettings:
        return settings or PSFDMSliceSettings(output=Path(gettempdir()))

    async def _generate_cli_args(
        self, *files: Path, settings: PSFDMSliceSettings
    ) -> list[str]:
        return generate_cli_args_for_slicer(
            ActionsOptions(slice=True),
            *files,
            OtherOptions(
                output=settings.output,
                datadir=Path(
                    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
                ),
            ),
            InputOptions(
                material_profile=(
                    settings.material_profile
                    or self._slicer_settings.material_profile
                    or None
                ),
                print_profile=(
                    settings.print_profile
                    or self._slicer_settings.print_profile
                ),
                printer_profile=(
                    settings.printer_profile
                    or self._slicer_settings.printer_profile
                ),
            ),
            *(
                options
                for options in (
                    settings.transform_options
                    or self.slicer_settings.transform_options,
                    settings.fff_options or self.slicer_settings.fff_options,
                )
                if options is not None
            ),
        )

    async def _slice(
        self, *files: Path, settings: PSFDMSliceSettings | None = None
    ) -> PSFDMSliceResult:
        settings = await self._get_settings(settings)

        run_result = PSFDMRunResult()
        await monitor_process(
            self.slicer_settings.slicer_path,
            *(await self._generate_cli_args(*files, settings=settings)),
            handle_finish_process=run_result._handle_finish,
            handle_init_process=run_result._handle_init,
            handle_readline=run_result._handle_runtime,
        )
        toml_result = await get_toml_slicer_infomation_from_gcode(
            run_result.slicing_path_result
        )
        return PSFDMSliceResult(
            **{
                **toml_result,
                "slice_settings": PSFDMSliceResultSettings.model_validate(
                    toml_result
                ),
                "gcode_path": run_result.slicing_path_result,
                "slicer_run_steps": run_result.slicer_run_steps,
                "slicer_run_warnings": run_result.slicer_run_warnings,
                "slice_time": timedelta(seconds=run_result.processing_time),
            }
        )

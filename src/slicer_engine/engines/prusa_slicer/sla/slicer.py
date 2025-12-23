from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir

import aiofiles.os
from uvtools import UVTools
from uvtools.core import UVToolsSettings

from slicer_engine.core.consts.prusa_slicer import (
    PATH_TO_PRUSA_SLICER_SLA_DATADIR,
)
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.prusa_slicer.model_validator import (
    PSSLAModelValidator,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
    InputOptions,
    OtherOptions,
    PSSLASliceResult,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.slicer_result_sla import (
    PSSLASliceResultSettings,
)
from slicer_engine.utils import (
    generate_cli_args_for_prusa_slicer,
    monitor_process,
)

from .slicer_run_result import (
    PSSLARunResult,
)

__all__ = ["PSSLASlicer"]


class PSSLASlicer(
    BaseSlicer[
        PSSLASlicerSettings,
        PSSLASliceSettings,
        PSSLASliceResult,
        PSSLAModelValidator,
    ]
):
    def __init__(
        self,
        *,
        slicer_settings: PSSLASlicerSettings,
        model_validator: PSSLAModelValidator,
        uvtools_settings: UVToolsSettings | None = None,
    ):
        self._slicer_settings = slicer_settings
        self._model_validator = model_validator
        super().__init__(
            slicer_settings=slicer_settings, model_validator=model_validator
        )
        self._uvtools = UVTools(uvtools_settings=uvtools_settings)

    @property
    def uvtools(self):
        return self._uvtools

    async def _get_settings(
        self, settings: PSSLASliceSettings | None
    ) -> PSSLASliceSettings:
        return settings or PSSLASliceSettings(output=Path(gettempdir()))

    async def _generate_cli_args(
        self, *files: Path, settings: PSSLASliceSettings
    ) -> list[str]:
        return generate_cli_args_for_prusa_slicer(
            ActionsOptions(slice=True),
            *files,
            OtherOptions(
                output=settings.output,
                datadir=Path(
                    PATH_TO_PRUSA_SLICER_SLA_DATADIR,
                ),
            ),
            InputOptions(
                load=[self.slicer_settings.config]
                if self.slicer_settings.config
                else None,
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
        )

    async def slice(
        self, *files: Path, settings: PSSLASliceSettings | None = None
    ) -> PSSLASliceResult:
        await self._model_validator.validate(*files)
        settings = await self._get_settings(settings)

        run_result = PSSLARunResult()
        await monitor_process(
            self.slicer_settings.slicer_path,
            *(await self._generate_cli_args(*files, settings=settings)),
            handle_finish_process=run_result._handle_finish,
            handle_init_process=run_result._handle_init,
            handle_readline=run_result._handle_runtime,
        )
        slicing_path_result_for_uvtools = Path(
            run_result.slicing_path_result.parent,
            run_result.slicing_path_result.name.replace(" ", "_"),
        )
        await aiofiles.os.rename(
            run_result.slicing_path_result,
            slicing_path_result_for_uvtools,
        )
        return PSSLASliceResult(
            **{
                "gcode_path": slicing_path_result_for_uvtools,
                "slicer_run_steps": run_result.slicer_run_steps,
                "slicer_run_warnings": run_result.slicer_run_warnings,
                "slice_time": timedelta(seconds=run_result.processing_time),
                "slice_settings": PSSLASliceResultSettings.model_validate(
                    (
                        await self.uvtools.print_properties(
                            slicing_path_result_for_uvtools
                        )
                    ).model_dump(mode="json")
                ),
            }
        )

from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir

from slicer_engine.core import (
    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
)
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.native_estimate import NativeEstimateRunResult
from slicer_engine.schemas.engines.estimate import PrintEstimate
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
        self, *files: Path, settings: PSFDMSliceSettings, estimate: bool = False
    ) -> list[str]:
        return generate_cli_args_for_slicer(
            ActionsOptions(estimate=True)
            if estimate
            else ActionsOptions(slice=True),
            *files,
            OtherOptions(
                output=None if estimate else settings.output,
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
                x
                for x in (
                    (
                        settings.transform_options
                        or self.slicer_settings.transform_options
                    ),
                    (
                        settings.advanced_options
                        or self.slicer_settings.advanced_options
                    ),
                    (
                        settings.bed_misc_options
                        or self.slicer_settings.bed_misc_options
                    ),
                    (
                        settings.cooling_misc_options
                        or self.slicer_settings.cooling_misc_options
                    ),
                    (
                        settings.extruders_options
                        or self.slicer_settings.extruders_options
                    ),
                    (
                        settings.extrusion_width_options
                        or self.slicer_settings.extrusion_width_options
                    ),
                    (
                        settings.filament_misc_options
                        or self.slicer_settings.filament_misc_options
                    ),
                    (
                        settings.first_layer_misc_options
                        or self.slicer_settings.first_layer_misc_options
                    ),
                    (
                        settings.fuzzy_skin_options
                        or self.slicer_settings.fuzzy_skin_options
                    ),
                    (
                        settings.gcode_misc_options
                        or self.slicer_settings.gcode_misc_options
                    ),
                    (
                        settings.infill_options
                        or self.slicer_settings.infill_options
                    ),
                    (
                        settings.ironing_options
                        or self.slicer_settings.ironing_options
                    ),
                    (
                        settings.layers_and_perimeters_options
                        or self.slicer_settings.layers_and_perimeters_options
                    ),
                    (
                        settings.machine_limits_options
                        or self.slicer_settings.machine_limits_options
                    ),
                    (
                        settings.misc_options
                        or self.slicer_settings.misc_options
                    ),
                    (
                        settings.retract_misc_options
                        or self.slicer_settings.retract_misc_options
                    ),
                    (
                        settings.skirt_and_brim_options
                        or self.slicer_settings.skirt_and_brim_options
                    ),
                    (
                        settings.speed_options
                        or self.slicer_settings.speed_options
                    ),
                    (
                        settings.support_material
                        or self.slicer_settings.support_material
                    ),
                    (
                        settings.travel_misc_options
                        or self.slicer_settings.travel_misc_options
                    ),
                    (
                        settings.wipe_options
                        or self.slicer_settings.wipe_options
                    ),
                    (
                        settings.wipe_tower_misc_options
                        or self.slicer_settings.wipe_tower_misc_options
                    ),
                )
                if x is not None
            ),
        )

    async def estimate(
        self, *files: Path, settings: PSFDMSliceSettings | None = None
    ) -> PrintEstimate:
        files, settings = await self._before_slice(*files, settings=settings)
        settings = await self._get_settings(settings)
        result = NativeEstimateRunResult(PSFDMRunResult())
        await monitor_process(
            self.slicer_settings.slicer_path,
            *(
                await self._generate_cli_args(
                    *files, settings=settings, estimate=True
                )
            ),
            handle_init_process=result._handle_init,
            handle_readline=result._handle_runtime,
            handle_finish_process=result._handle_finish,
        )
        return result.estimate_result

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

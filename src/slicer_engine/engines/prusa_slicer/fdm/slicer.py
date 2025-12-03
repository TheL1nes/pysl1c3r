from datetime import timedelta
from pathlib import Path
from tempfile import gettempdir

from slicer_engine.core import (
    PATH_TO_PRUSA_SCLIER_FDM_DATADIR,
    PRUSA_SLICER_ALLOWED_MESH_FILES,
    ModelToSmallError,
)
from slicer_engine.engines.base import BaseSlicer, IModelInfo
from slicer_engine.engines.prusa_slicer.model_info import PSModelInfo
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
    InputOptions,
    OtherOptions,
    PSFDMSliceResult,
    PSFDMSliceResultSettings,
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSModelInfomation,
)
from slicer_engine.utils import (
    generate_cli_args_for_prusa_slicer,
    get_toml_slicer_infomation_from_gcode,
    monitor_process,
)

from .slicer_run_result import PSFDMRunResult

__all__ = ["PSFDMSlicer"]


class PSFDMSlicer(
    BaseSlicer[PSFDMSlicerSettings, PSFDMSliceSettings, PSFDMSliceResult]
):
    def __init__(
        self,
        *,
        slicer_settings: PSFDMSlicerSettings,
        model_info: IModelInfo[PSModelInfomation] | None = None,
    ):
        super().__init__(slicer_settings=slicer_settings)
        self._model_info = model_info or PSModelInfo(
            slicer_settings=slicer_settings
        )

    async def _validate_files(self, *files: Path):
        if not files:
            raise ValueError("Not provide files")
        elif not_allowed_files := list(
            filter(
                lambda file: "." + file.name.split(".")[-1]
                not in PRUSA_SLICER_ALLOWED_MESH_FILES,
                files,
            )
        ):
            raise FileExistsError(f"Not allowed files: {not_allowed_files}")
        elif not_exists_files := list(
            filter(
                lambda file: not file.is_file(),
                files,
            )
        ):
            raise FileExistsError(f"Not exists files : {not_exists_files}")

        models_information = await self._model_info.info(*files)
        for model_info in models_information:
            if model_info.volume < 0.1:
                raise ModelToSmallError(
                    None, f"Model {model_info.filename} to small", [], {}
                )

    async def _get_settings(
        self, settings: PSFDMSliceSettings | None
    ) -> PSFDMSliceSettings:
        return settings or PSFDMSliceSettings(output=Path(gettempdir()))

    async def _generate_cli_args(
        self, *files: Path, settings: PSFDMSliceSettings
    ) -> list[str]:
        return generate_cli_args_for_prusa_slicer(
            ActionsOptions(slice=True),
            *files,
            OtherOptions(
                output=settings.output,
                datadir=Path(
                    PATH_TO_PRUSA_SCLIER_FDM_DATADIR,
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
            *(
                x
                for x in (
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

    async def slice(
        self, *files: Path, settings: PSFDMSliceSettings | None = None
    ) -> PSFDMSliceResult:
        await self._validate_files(*files)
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

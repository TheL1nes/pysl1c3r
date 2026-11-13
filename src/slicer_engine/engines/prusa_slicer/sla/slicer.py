from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from slicer_engine.core import PATH_TO_PRUSA_SLICER_SLA_DATADIR
from slicer_engine.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.plate_result import (
    PrusaPlateEstimate,
    PrusaPlateObject,
    PrusaPlateSliceResult,
)
from slicer_engine.schemas.engines.slice_result import SliceResult

from .. import prusa
from ..common import PSCommonSlicer
from ..common.errors import prusa_errors
from .model_validator import PSSLAModelValidator

__all__ = ["PSSLASlicer"]


class PSSLASlicer(
    PSCommonSlicer[PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator]
):
    profile_directories = (
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "printer",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_print",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_material",
    )

    def plate_objects(
        self,
        file: Path,
        *,
        plate_id: int,
        settings: PSSLASliceSettings | None = None,
    ) -> list[PrusaPlateObject]:
        return self.inspect_plate_objects(
            file, plate_id=plate_id, settings=settings, technology="sla"
        )

    def validate_configuration(
        self, *, settings: PSSLASliceSettings | None = None
    ) -> ConfigurationValidation:
        return self.check_configuration(settings=settings, technology="sla")

    def validate_model_configuration(
        self, *files: Path, settings: PSSLASliceSettings | None = None
    ) -> ConfigurationValidation:
        return self.check_model_configuration(
            *files, settings=settings, technology="sla"
        )

    def validate_build_volume(
        self, file: Path, *, settings: PSSLASliceSettings | None = None
    ) -> BuildVolumeValidation:
        return self.check_build_volume(
            file, settings=settings, technology="sla"
        )

    def __init__(
        self,
        *,
        slicer_settings: PSSLASlicerSettings | None = None,
        model_validator: PSSLAModelValidator,
    ):
        super().__init__(
            slicer_settings=slicer_settings or PSSLASlicerSettings(),
            model_validator=model_validator,
        )

    def estimate(
        self,
        *files: Path,
        settings: PSSLASliceSettings | None = None,
    ) -> PrintEstimate:
        files, settings = self._before_slice(*files, settings=settings)
        profiles, options = self.configuration(settings)
        transforms_json = self.transform_configuration(settings)
        plate_id = self.selected_plate(settings)
        with prusa_errors():
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                "sla",
                "",
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
                plate_id,
            )
        estimate = PrintEstimate.model_validate(
            result.estimate, from_attributes=True
        )
        if plate_id:
            return PrusaPlateEstimate(
                **estimate.model_dump(), plate_id=plate_id
            )
        return estimate

    def _slice(
        self,
        *files: Path,
        settings: PSSLASliceSettings | None = None,
    ) -> SliceResult[PrintOptions]:
        profiles, options = self.configuration(settings)
        directory = settings.output if settings else Path(gettempdir())
        output = (directory / f"{uuid4().hex}").resolve()
        transforms_json = self.transform_configuration(settings)
        plate_id = self.selected_plate(settings)
        with prusa_errors():
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                "sla",
                str(output),
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
                plate_id,
            )
        slice_result = SliceResult[PrintOptions](
            estimate=PrintEstimate.model_validate(
                result.estimate, from_attributes=True
            ),
            output_path=Path(result.output_path),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )
        if plate_id:
            return PrusaPlateSliceResult(
                **slice_result.model_dump(), plate_id=plate_id
            )
        return slice_result

from pathlib import Path
from tempfile import gettempdir
from typing import ClassVar
from uuid import uuid4

from pysl1c3r.core import PATH_TO_PRUSA_SLICER_SLA_DATADIR, PrintTechnology
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import (
    PrusaPrintEstimate,
    PrusaSliceResult,
)

from .. import prusa
from ..common import PSCommonSlicer
from ..common.errors import prusa_errors
from .model_validator import PSSLAModelValidator

__all__ = ["PSSLASlicer"]


class PSSLASlicer(
    PSCommonSlicer[PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator]
):
    profile_directories: ClassVar[tuple[Path, Path, Path]] = (
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "printer",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_print",
        PATH_TO_PRUSA_SLICER_SLA_DATADIR / "sla_material",
    )

    def validate_configuration(
        self, *files: Path, settings: PSSLASliceSettings | None = None
    ) -> ConfigurationValidation:
        return self.check_configuration(
            *files, settings=settings, technology=PrintTechnology.SLA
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
    ) -> PrusaPrintEstimate:
        files, settings = self._before_slice(*files, settings=settings)
        plate_id = self.selected_plate(files, settings)
        profiles, options = self.configuration(settings)
        transforms_json = self.transform_configuration(settings)
        with prusa_errors():
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                PrintTechnology.SLA,
                "",
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
                plate_id,
                self.priority_profiles(profiles, settings),
            )
        return PrusaPrintEstimate.model_validate(
            result.estimate, from_attributes=True
        ).model_copy(update={"plate_id": plate_id or None})

    def _slice(
        self,
        *files: Path,
        settings: PSSLASliceSettings | None = None,
    ) -> PrusaSliceResult:
        plate_id = self.selected_plate(files, settings)
        profiles, options = self.configuration(settings)
        directory = settings.output if settings else Path(gettempdir())
        output = (directory / f"{uuid4().hex}").resolve()
        transforms_json = self.transform_configuration(settings)
        with prusa_errors():
            result = prusa.run(
                [str(file.resolve()) for file in files],
                options,
                [str(profile.resolve()) for profile in profiles],
                transforms_json,
                PrintTechnology.SLA,
                str(output),
                "",
                self.slicer_settings.threads,
                self.slicer_settings.release_memory,
                plate_id,
                self.priority_profiles(profiles, settings),
            )
        return PrusaSliceResult(
            plate_id=plate_id or None,
            estimate=PrusaPrintEstimate.model_validate(
                result.estimate, from_attributes=True
            ),
            output_path=Path(result.output_path),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )

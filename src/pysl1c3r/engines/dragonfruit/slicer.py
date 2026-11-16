import json
from pathlib import Path
from uuid import uuid4

from pydantic import JsonValue, TypeAdapter

from pysl1c3r.core import InvalidSlicerSettingsError, LayerPreviewError
from pysl1c3r.engines.base import BaseSlicer
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationError,
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit.models import (
    DragonfruitEstimateResult,
    Estimate,
    EstimateSettings,
    SliceJob,
    SliceResult,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    MaterialTiming,
)

from . import bindings
from .errors import dragonfruit_errors
from .model_validator import DragonfruitModelValidator

__all__ = ["DragonfruitSlicerSlicer"]


class DragonfruitSlicerSlicer(
    BaseSlicer[
        DragonfruitSlicerSettings,
        DragonfruitSliceSettings,
        SliceResult,
        DragonfruitModelValidator,
    ]
):
    def validate_configuration(
        self, *, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        errors: list[ConfigurationError] = []
        try:
            with dragonfruit_errors():
                bindings.validate_settings(
                    self.configuration(settings).model_dump_json()
                )
        except InvalidSlicerSettingsError as error:
            errors.append(
                ConfigurationError(message=error.detail or str(error))
            )
        return ConfigurationValidation(
            valid=not errors,
            errors=errors,
            skipped=(
                "model",
                "supports",
                "max_print_height",
                "layer_count",
                "profile_compatibility",
                "profile_vendor",
            ),
        )

    def validate_model_configuration(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        report = self.validate_configuration(settings=settings)
        if not report.valid:
            return report
        configuration = self.configuration(settings)
        with dragonfruit_errors():
            fits = bindings.fits_build_volume(
                [file.resolve() for file in files],
                configuration.model_dump_json(),
            )
        errors = (
            []
            if fits
            else [
                ConfigurationError(
                    setting="build_volume",
                    message="Models do not fit the configured build volume",
                )
            ]
        )
        return ConfigurationValidation(
            valid=not errors,
            errors=errors,
            skipped=(
                "geometry",
                "supports",
                "layer_count",
                "profile_compatibility",
                "profile_vendor",
            )
            + (
                ("max_print_height",)
                if configuration.max_print_height_mm is None
                else ()
            ),
        )

    def validate_build_volume(
        self, file: Path, *, settings: DragonfruitSliceSettings | None = None
    ) -> BuildVolumeValidation:
        self._model_validator.validate(file)
        configuration = self.configuration(settings)
        with dragonfruit_errors():
            fits = bindings.fits_build_volume(
                [file.resolve()], configuration.model_dump_json()
            )
        return BuildVolumeValidation(
            fits=fits,
            checked=("bed_shape", "max_print_height")
            if configuration.max_print_height_mm is not None
            else ("bed_shape",),
            skipped=(
                "geometry",
                "supports",
                "material",
                "arrangement",
            )
            + (
                ("max_print_height",)
                if configuration.max_print_height_mm is None
                else ()
            ),
        )

    def configuration(
        self, settings: DragonfruitSliceSettings | None
    ) -> EstimateSettings:
        values = self.slicer_settings.model_dump(
            include=set(EstimateSettings.model_fields)
        )
        if settings:
            if settings.estimate:
                values.update(settings.estimate.model_dump(exclude_unset=True))
            values.update(
                settings.job.model_dump(
                    include={
                        "build_width_mm",
                        "build_depth_mm",
                        "layer_height_mm",
                    },
                    exclude_unset=True,
                )
            )
        return EstimateSettings.model_validate(values)

    def prepare_job(
        self,
        settings: DragonfruitSliceSettings,
        estimate_settings: EstimateSettings,
    ) -> SliceJob:
        job = settings.job.model_copy(
            update={
                "build_width_mm": estimate_settings.build_width_mm,
                "build_depth_mm": estimate_settings.build_depth_mm,
                "layer_height_mm": estimate_settings.layer_height_mm,
            }
        )
        metadata = TypeAdapter(dict[str, JsonValue]).validate_json(
            job.metadata_json
        )
        material = metadata.setdefault("material", {})
        if not isinstance(material, dict):
            raise ValueError("Dragonfruit material metadata must be an object")
        timing = MaterialTiming(
            normalExposureSec=estimate_settings.exposure_time_s,
            bottomExposureSec=estimate_settings.bottom_exposure_time_s,
            bottomLayerCount=estimate_settings.bottom_layer_count,
            liftDistanceMm=estimate_settings.lift_distance_mm,
            liftSpeedMmMin=estimate_settings.lift_speed_mm_min,
            retractSpeedMmMin=estimate_settings.retract_speed_mm_min,
            bottomLiftDistanceMm=estimate_settings.lift_distance_mm,
            bottomLiftSpeedMmMin=estimate_settings.lift_speed_mm_min,
            bottomRetractSpeedMmMin=estimate_settings.retract_speed_mm_min,
            waitTimeBeforeCureSec=estimate_settings.wait_before_exposure_s,
            waitTimeAfterCureSec=estimate_settings.wait_after_exposure_s,
            bottomWaitTimeBeforeCureSec=estimate_settings.wait_before_exposure_s,
            bottomWaitTimeAfterCureSec=estimate_settings.wait_after_exposure_s,
        )
        material.update(timing.model_dump(mode="json", by_alias=True))
        job.metadata_json = json.dumps(metadata)
        return job

    def estimate(
        self,
        *files: Path,
        settings: DragonfruitSliceSettings | None = None,
        output_mesh: Path | None = None,
    ) -> DragonfruitEstimateResult:
        files, settings = self._before_slice(*files, settings=settings)
        settings = settings or DragonfruitSliceSettings()
        configuration = self.configuration(settings)
        job = self.prepare_job(settings, configuration)
        with dragonfruit_errors():
            result = bindings.estimate(
                [file.resolve() for file in files],
                configuration.model_dump_json(),
                output_mesh.resolve() if output_mesh else None,
                job.model_dump_json(),
            )
        return DragonfruitEstimateResult(
            **Estimate.model_validate_json(result).model_dump(),
            settings=configuration,
        )

    def _slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> SliceResult:
        settings = settings or DragonfruitSliceSettings()
        estimate_settings = self.configuration(settings)
        job = self.prepare_job(settings, estimate_settings)
        output = (
            settings.output / f"{uuid4().hex}{job.output_format}"
        ).resolve()
        with dragonfruit_errors():
            result = bindings.slice(
                [file.resolve() for file in files],
                estimate_settings.model_dump_json(),
                job.model_dump_json(),
                output,
            )
        estimate = Estimate.model_validate_json(result)
        job.total_layers = estimate.layers
        job.model_triangle_count = estimate.model_triangle_count
        return SliceResult(output_path=output, estimate=estimate, settings=job)

    def preview_layers(self, archive: Path, layers: range) -> dict[int, bytes]:
        if any(layer < 1 for layer in layers):
            raise ValueError("Layer numbers start at one")
        with native_errors(LayerPreviewError):
            with dragonfruit_errors():
                images = bindings.preview_layers(
                    archive.resolve(), list(layers)
                )
        return {
            layer: bytes(image)
            for layer, image in zip(layers, images, strict=True)
        }

import json
from pathlib import Path
from uuid import uuid4

from pydantic import JsonValue, TypeAdapter

from pysl1c3r.core import LayerPreviewError
from pysl1c3r.engines.base import BaseSlicer
from pysl1c3r.engines.common.native_errors import native_errors
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationCheck,
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit.models import (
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
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        files, settings = self._before_slice(*files, settings=settings)
        configuration = self.configuration(settings)
        with dragonfruit_errors():
            fits = bindings.fits_build_volume(
                [file.resolve() for file in files],
                configuration.model_dump_json(),
            )
        skipped = [
            ConfigurationCheck.GEOMETRY,
            ConfigurationCheck.PRINT_CONFIGURATION,
            ConfigurationCheck.PROFILE_COMPATIBILITY,
            ConfigurationCheck.SUPPORTS,
        ]
        if configuration.build_height_mm is None:
            skipped.append(ConfigurationCheck.HEIGHT)
        return ConfigurationValidation(
            fits=fits,
            model_checked=True,
            print_checked=False,
            errors=[]
            if fits
            else [
                "Model and support bases do not fit the configured build volume"
            ],
            skipped=skipped,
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
    ) -> Estimate:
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
        return Estimate.model_validate_json(result)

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
            images = bindings.preview_layers(archive.resolve(), list(layers))
        return {
            layer: bytes(image)
            for layer, image in zip(layers, images, strict=True)
        }

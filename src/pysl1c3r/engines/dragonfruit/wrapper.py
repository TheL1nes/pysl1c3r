from pathlib import Path

from pysl1c3r.engines.base import BaseSLASlicerEngine
from pysl1c3r.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitEstimateResult,
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    ModelInfo,
    SliceResult,
)

from .model_info import DragonfruitModelInfo
from .model_validator import DragonfruitModelValidator
from .project_exporter import DragonfruitProjectExporter
from .slicer import DragonfruitSlicerSlicer

__all__ = ["DragonfruitSlicer"]


class DragonfruitSlicer(
    BaseSLASlicerEngine[
        DragonfruitSlicerSettings,
        DragonfruitSliceSettings,
        SliceResult,
        ModelInfo,
        DragonfruitSliceSettings,
        DragonfruitEstimateResult,
    ]
):
    def __init__(
        self, *, slicer_settings: DragonfruitSlicerSettings | None = None
    ):
        super().__init__(
            slicer_settings=slicer_settings or DragonfruitSlicerSettings()
        )
        self.model_info = DragonfruitModelInfo(
            slicer_settings=self.slicer_settings
        )
        self.model_validator = DragonfruitModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer = DragonfruitSlicerSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter = DragonfruitProjectExporter(
            slicer_settings=self.slicer_settings
        )

    def info(self, *files: Path) -> list[ModelInfo]:
        return self.model_info.info(*files)

    def validate_build_volume(
        self, file: Path, *, settings: DragonfruitSliceSettings | None = None
    ) -> BuildVolumeValidation:
        return self.slicer.validate_build_volume(file, settings=settings)

    def validate_configuration(
        self, *, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_configuration(settings=settings)

    def validate_model_configuration(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_model_configuration(
            *files, settings=settings
        )

    def estimate(
        self,
        *files: Path,
        settings: DragonfruitSliceSettings | None = None,
        output_mesh: Path | None = None,
    ) -> DragonfruitEstimateResult:
        return self.slicer.estimate(
            *files, settings=settings, output_mesh=output_mesh
        )

    def slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> SliceResult:
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )

    def preview_layers(self, archive: Path, layers: range) -> dict[int, bytes]:
        return self.slicer.preview_layers(archive, layers)

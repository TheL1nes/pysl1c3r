from pathlib import Path

from pysl1c3r.engines.base import BaseSLASlicerEngine
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    Estimate,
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
        Estimate,
    ]
):
    """Use Dragonfruit to inspect, validate, estimate and slice SLA models."""

    def __init__(
        self, *, slicer_settings: DragonfruitSlicerSettings | None = None
    ):
        super().__init__(
            slicer_settings=slicer_settings or DragonfruitSlicerSettings()
        )
        self.model_info: DragonfruitModelInfo = DragonfruitModelInfo(
            slicer_settings=self.slicer_settings
        )
        self.model_validator: DragonfruitModelValidator = (
            DragonfruitModelValidator(
                slicer_settings=self.slicer_settings, model_info=self.model_info
            )
        )
        self.slicer: DragonfruitSlicerSlicer = DragonfruitSlicerSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter: DragonfruitProjectExporter = (
            DragonfruitProjectExporter(slicer_settings=self.slicer_settings)
        )

    def info(self, *files: Path) -> list[ModelInfo]:
        """Return model information for each input file."""
        return self.model_info.info(*files)

    def validate_configuration(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> ConfigurationValidation:
        """Check a print configuration without slicing.

        Inspect ``errors`` and ``skipped`` for failures and unchecked items.
        This does not guarantee a printable result.
        """
        return self.slicer.validate_configuration(*files, settings=settings)

    def estimate(
        self,
        *files: Path,
        settings: DragonfruitSliceSettings | None = None,
        output_mesh: Path | None = None,
    ) -> Estimate:
        """Estimate print time and material without exporting a print file."""
        return self.slicer.estimate(
            *files, settings=settings, output_mesh=output_mesh
        )

    def slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> SliceResult:
        """Slice input models and return the result."""
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )

    def preview_layers(self, archive: Path, layers: range) -> dict[int, bytes]:
        return self.slicer.preview_layers(archive, layers)

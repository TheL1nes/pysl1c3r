from pathlib import Path

from slicer_engine.engines.base import BaseFDMSlicerEngine
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

from .model_info import OrcaSlicerModelInfo
from .model_validator import OrcaSlicerModelValidator
from .project_exporter import OrcaSlicerProjectExporter
from .slicer import OrcaSlicerSlicer

__all__ = ["OrcaSlicer"]


class OrcaSlicer(
    BaseFDMSlicerEngine[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        SliceResult[PrintOptions],
        OrcaSlicerModelInfomation,
        OrcaSlicerSliceSettingsType,
        PrintEstimate,
    ]
):
    def __init__(
        self, *, slicer_settings: OrcaSlicerSlicerSettingsType | None = None
    ):
        super().__init__(
            slicer_settings=slicer_settings or OrcaSlicerBBLSlicerSettings()
        )
        self.model_info = OrcaSlicerModelInfo(
            slicer_settings=self.slicer_settings
        )
        self.model_validator = OrcaSlicerModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer = OrcaSlicerSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter = OrcaSlicerProjectExporter(
            slicer_settings=self.slicer_settings
        )

    def info(self, *files: Path) -> list[OrcaSlicerModelInfomation]:
        return self.model_info.info(*files)

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> PrintEstimate:
        return self.slicer.estimate(*files, settings=settings)

    def validate_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_configuration(*files, settings=settings)

    def slice(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> SliceResult[PrintOptions]:
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )

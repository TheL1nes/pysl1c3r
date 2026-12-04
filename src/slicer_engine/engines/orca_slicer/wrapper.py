from pathlib import Path

from slicer_engine.engines.base import BaseFDMSlicerEngine
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from slicer_engine.schemas.engines.model_preview import (
    ModelPreview,
    ModelPreviewSettings,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.schemas.engines.orca_slicer.estimate import (
    OrcaPrintEstimate,
    OrcaSliceResult,
)
from slicer_engine.schemas.engines.project_3mf import Project3MFCreate

from .model_info import OrcaSlicerModelInfo
from .model_validator import OrcaSlicerModelValidator
from .project_exporter import OrcaSlicerProjectExporter
from .slicer import OrcaMeshBuilder, OrcaSlicerSlicer

__all__ = ["OrcaSlicer"]


class OrcaSlicer(
    BaseFDMSlicerEngine[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        OrcaSliceResult,
        OrcaSlicerModelInfomation,
        OrcaSlicerSliceSettingsType,
        OrcaPrintEstimate,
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

    def preview_model(
        self, file: Path, *, settings: ModelPreviewSettings | None = None
    ) -> ModelPreview:
        return self.slicer.preview_model(file, settings=settings)

    def prepare_mesh(self, file: Path) -> OrcaMeshBuilder:
        return self.slicer.prepare_mesh(file)

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> OrcaPrintEstimate:
        return self.slicer.estimate(*files, settings=settings)

    def validate_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_configuration(*files, settings=settings)

    def slice(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> OrcaSliceResult:
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )

    def create_project(
        self, project: Project3MFCreate, *, output_file_path: Path
    ) -> Path:
        return self.project_exporter.create(
            project, output_file_path=output_file_path
        )

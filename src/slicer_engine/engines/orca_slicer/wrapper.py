from pathlib import Path

from slicer_engine.engines.base import BaseFDMSlicerEngine
from slicer_engine.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from slicer_engine.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from slicer_engine.schemas.engines.model_preview import (
    ModelPreview,
    ModelPreviewObject,
    ModelPreviewSettings,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaPreparedMesh,
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerModelInfomation,
    OrcaSlicerPlateModelInformation,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.schemas.engines.orca_slicer.estimate import (
    OrcaPrintEstimate,
    OrcaSliceResult,
)

from .model_info import OrcaSlicerModelInfo
from .model_validator import OrcaSlicerModelValidator
from .project_exporter import OrcaSlicerProjectExporter
from .slicer import OrcaSlicerSlicer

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

    def list_preview_objects(
        self, file: Path, *, plate_id: int | None = None
    ) -> list[ModelPreviewObject]:
        return self.model_info.list_preview_objects(file, plate_id=plate_id)

    def validate_build_volume(
        self, file: Path, *, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> BuildVolumeValidation:
        return self.slicer.validate_build_volume(file, settings=settings)

    def validate_configuration(
        self, *, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_configuration(settings=settings)

    def validate_model_configuration(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_model_configuration(
            *files, settings=settings
        )

    def prepare_mesh(
        self,
        file: Path,
        *,
        output_file_path: Path,
        auto_orient: bool = True,
        rotate_z: float = 0,
    ) -> OrcaPreparedMesh:
        return self.slicer.prepare_mesh(
            file,
            output_file_path=output_file_path,
            auto_orient=auto_orient,
            rotate_z=rotate_z,
        )

    def info_plate(
        self, file: Path, *, plate_id: int
    ) -> OrcaSlicerPlateModelInformation:
        return self.model_info.info_plate(file, plate_id=plate_id)

    def estimate(
        self,
        *files: Path,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> OrcaPrintEstimate:
        return self.slicer.estimate(*files, settings=settings)

    def slice(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> OrcaSliceResult:
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )

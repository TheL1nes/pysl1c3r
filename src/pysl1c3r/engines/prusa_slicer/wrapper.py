from abc import ABC
from pathlib import Path
from typing import Annotated, Generic, TypeVar

from pydantic import Field, FilePath, validate_call

from pysl1c3r.engines.base import (
    BaseFDMSlicerEngine,
    BaseProjectExporter,
    BaseSLASlicerEngine,
    BaseSlicerEngine,
    IModelValidator,
)
from pysl1c3r.schemas.engines.build_volume_validation import (
    BuildVolumeValidation,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSModelInfomation,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.estimate import PrusaEstimateResult
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import (
    PrusaPlateObject,
)
from pysl1c3r.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)
from pysl1c3r.schemas.engines.slice_result import SliceResult

from .common import PSCommonSlicer, PSModelInfo
from .fdm import PSFDMModelValidator, PSFDMProjectExporter, PSFDMSlicer
from .sla import PSSLAModelValidator, PSSLAProjectExporter, PSSLASlicer

__all__ = ["PrusaSlicer", "PrusaSlicerFDM", "PrusaSlicerSLA"]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=PSSlicerSettings)
ModelValidatorType = TypeVar("ModelValidatorType", bound=IModelValidator)
SliceSettingsType = TypeVar("SliceSettingsType", bound=PSSliceSettings)


class BasePrusaSlicer(
    BaseSlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        SliceResult[PrintOptions],
        PSModelInfomation,
        SliceSettingsType,
        PrusaEstimateResult,
    ],
    Generic[SlicerSettingsType, SliceSettingsType, ModelValidatorType],  # noqa: UP046
    ABC,
):
    slicer: PSCommonSlicer[
        SlicerSettingsType, SliceSettingsType, ModelValidatorType
    ]
    model_validator: ModelValidatorType
    project_exporter: BaseProjectExporter[
        SlicerSettingsType, ModelValidatorType
    ]

    def __init__(self, *, slicer_settings: SlicerSettingsType):
        super().__init__(slicer_settings=slicer_settings)
        self.model_info = PSModelInfo[SlicerSettingsType](
            slicer_settings=self.slicer_settings
        )

    def info(self, *files: Path) -> list[PSModelInfomation]:
        return self.model_info.info(*files)

    @validate_call
    def plate_objects(
        self,
        file: FilePath,
        *,
        plate_id: Annotated[int, Field(ge=1)],
        settings: SliceSettingsType | None = None,
    ) -> list[PrusaPlateObject]:
        return self.slicer.plate_objects(
            file, plate_id=plate_id, settings=settings
        )

    def validate_build_volume(
        self, file: Path, *, settings: SliceSettingsType | None = None
    ) -> BuildVolumeValidation:
        return self.slicer.validate_build_volume(file, settings=settings)

    def validate_configuration(
        self, *, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_configuration(settings=settings)

    def validate_model_configuration(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation:
        return self.slicer.validate_model_configuration(
            *files, settings=settings
        )

    def estimate(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> PrusaEstimateResult:
        return self.slicer.estimate(*files, settings=settings)

    def slice(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> SliceResult[PrintOptions]:
        return self.slicer.slice(*files, settings=settings)

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        return self.project_exporter.export(
            *files, output_file_path=output_file_path
        )


class PrusaSlicer(
    BasePrusaSlicer[
        PSFDMSlicerSettings, PSFDMSliceSettings, PSFDMModelValidator
    ],
    BaseFDMSlicerEngine[
        PSFDMSlicerSettings,
        PSFDMSliceSettings,
        SliceResult[PrintOptions],
        PSModelInfomation,
        PSFDMSliceSettings,
        PrusaEstimateResult,
    ],
):
    def __init__(self, *, slicer_settings: PSFDMSlicerSettings | None = None):
        super().__init__(
            slicer_settings=slicer_settings or PSFDMSlicerSettings()
        )
        self.model_validator = PSFDMModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer = PSFDMSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter = PSFDMProjectExporter(
            slicer_settings=self.slicer_settings
        )


PrusaSlicerFDM = PrusaSlicer


class PrusaSlicerSLA(
    BasePrusaSlicer[
        PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator
    ],
    BaseSLASlicerEngine[
        PSSLASlicerSettings,
        PSSLASliceSettings,
        SliceResult[PrintOptions],
        PSModelInfomation,
        PSSLASliceSettings,
        PrusaEstimateResult,
    ],
):
    def __init__(self, *, slicer_settings: PSSLASlicerSettings | None = None):
        super().__init__(
            slicer_settings=slicer_settings or PSSLASlicerSettings()
        )
        self.model_validator = PSSLAModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer = PSSLASlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter = PSSLAProjectExporter(
            slicer_settings=self.slicer_settings
        )

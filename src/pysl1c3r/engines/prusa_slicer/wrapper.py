from abc import ABC
from pathlib import Path
from typing import Generic, TypeVar

from pysl1c3r.engines.base import (
    BaseFDMSlicerEngine,
    BaseProjectExporter,
    BaseSLASlicerEngine,
    BaseSlicerEngine,
    IModelValidator,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSModelInfomation,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.plate_result import (
    PrusaPrintEstimate,
    PrusaSliceResult,
)
from pysl1c3r.schemas.engines.prusa_slicer.slice_settings import (
    PSSliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.slicer_settings import (
    PSSlicerSettings,
)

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
        PrusaSliceResult,
        PSModelInfomation,
        SliceSettingsType,
    ],
    Generic[SlicerSettingsType, SliceSettingsType, ModelValidatorType],  # noqa: UP046
    ABC,
):
    slicer: PSCommonSlicer[
        SlicerSettingsType,
        SliceSettingsType,
        ModelValidatorType,
    ]
    model_validator: ModelValidatorType
    project_exporter: BaseProjectExporter[
        SlicerSettingsType, ModelValidatorType
    ]

    def __init__(self, *, slicer_settings: SlicerSettingsType):
        super().__init__(slicer_settings=slicer_settings)
        self.model_info: PSModelInfo[SlicerSettingsType] = PSModelInfo[
            SlicerSettingsType
        ](slicer_settings=self.slicer_settings)

    def info(self, *files: Path) -> list[PSModelInfomation]:
        """Return model information for each input file."""
        return self.model_info.info(*files)

    def estimate(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> PrusaPrintEstimate:
        """Estimate print time and material without exporting a print file."""
        return self.slicer.estimate(*files, settings=settings)

    def validate_configuration(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> ConfigurationValidation:
        """Check a print configuration without slicing.

        Inspect ``errors`` and ``skipped`` for failures and unchecked items.
        This does not guarantee a printable result.
        """
        return self.slicer.validate_configuration(*files, settings=settings)

    def slice(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> PrusaSliceResult:
        """Slice input models and return the output path and print estimate."""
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
        PrusaSliceResult,
        PSModelInfomation,
        PSFDMSliceSettings,
    ],
):
    """Use PrusaSlicer to inspect, validate, estimate and slice FDM models."""

    def __init__(self, *, slicer_settings: PSFDMSlicerSettings | None = None):
        super().__init__(
            slicer_settings=slicer_settings or PSFDMSlicerSettings()
        )
        self.model_validator: PSFDMModelValidator = PSFDMModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer: PSCommonSlicer[
            PSFDMSlicerSettings, PSFDMSliceSettings, PSFDMModelValidator
        ] = PSFDMSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter: BaseProjectExporter[
            PSFDMSlicerSettings, PSFDMModelValidator
        ] = PSFDMProjectExporter(slicer_settings=self.slicer_settings)

    def create_project(
        self, project: Project3MFCreate, *, output_file_path: Path
    ) -> Path:
        if not isinstance(self.project_exporter, PSFDMProjectExporter):
            raise TypeError("Project creation requires an FDM project exporter")
        return self.project_exporter.create(
            project, output_file_path=output_file_path
        )


PrusaSlicerFDM = PrusaSlicer


class PrusaSlicerSLA(
    BasePrusaSlicer[
        PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator
    ],
    BaseSLASlicerEngine[
        PSSLASlicerSettings,
        PSSLASliceSettings,
        PrusaSliceResult,
        PSModelInfomation,
        PSSLASliceSettings,
    ],
):
    """Use PrusaSlicer to inspect, validate, estimate and slice SLA models."""

    def __init__(self, *, slicer_settings: PSSLASlicerSettings | None = None):
        super().__init__(
            slicer_settings=slicer_settings or PSSLASlicerSettings()
        )
        self.model_validator: PSSLAModelValidator = PSSLAModelValidator(
            slicer_settings=self.slicer_settings, model_info=self.model_info
        )
        self.slicer: PSCommonSlicer[
            PSSLASlicerSettings, PSSLASliceSettings, PSSLAModelValidator
        ] = PSSLASlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.model_validator,
        )
        self.project_exporter: BaseProjectExporter[
            PSSLASlicerSettings, PSSLAModelValidator
        ] = PSSLAProjectExporter(slicer_settings=self.slicer_settings)

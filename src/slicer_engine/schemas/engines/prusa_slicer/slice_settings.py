from pydantic import DirectoryPath

from slicer_engine.core import (
    BaseSliceSettings,
    PrusaSlicerFDMMaterialProfileType,
    PrusaSlicerFDMPrinterProfileType,
    PrusaSlicerFDMPrintProfileType,
    PrusaSlicerSLAMaterialProfileType,
    PrusaSlicerSLAPrinterProfileType,
    PrusaSlicerSLAPrintProfileType,
)

from .options import (
    PrusaSlicerFFFOptions,
    PrusaSlicerSLAOptions,
    TransformOptions,
)

__all__ = ["PSFDMSliceSettings", "PSSLASliceSettings", "PSSliceSettings"]


class PSSliceSettings(BaseSliceSettings):
    output: DirectoryPath
    material_profile: str | None = None
    print_profile: str | None = None
    printer_profile: str | None = None
    transform_options: TransformOptions | None = None


class PSFDMSliceSettings(PSSliceSettings):
    material_profile: str | PrusaSlicerFDMMaterialProfileType | None = None
    print_profile: str | PrusaSlicerFDMPrintProfileType | None = None
    printer_profile: str | PrusaSlicerFDMPrinterProfileType | None = None

    #: Every option an FFF slice accepts, generated from the PrusaSlicer
    #: sources. Replaces the 21 hand-grouped models; the keys are unchanged, so
    #: ``InfillOptions(fill_density=20)`` becomes
    #: ``PrusaSlicerFFFOptions(fill_density=20)``.
    fff_options: PrusaSlicerFFFOptions | None = None


class PSSLASliceSettings(PSSliceSettings):
    material_profile: str | PrusaSlicerSLAMaterialProfileType | None = None
    print_profile: str | PrusaSlicerSLAPrintProfileType | None = None
    printer_profile: str | PrusaSlicerSLAPrinterProfileType | None = None

    #: Every option an SLA slice accepts. See :class:`PSFDMSliceSettings` for
    #: the migration from the six hand-grouped models.
    sla_options: PrusaSlicerSLAOptions | None = None

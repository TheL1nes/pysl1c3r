from slicer_engine.core import (
    BaseSlicerSettings,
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

__all__ = ["PSFDMSlicerSettings", "PSSLASlicerSettings", "PSSlicerSettings"]


class PSSlicerSettings(BaseSlicerSettings):
    material_profile: str | None = None
    print_profile: str | None = None
    printer_profile: str | None = None
    transform_options: TransformOptions | None = None


class PSFDMSlicerSettings(PSSlicerSettings):
    material_profile: str | PrusaSlicerFDMMaterialProfileType | None = (
        "Bambu PLA"
    )
    print_profile: str | PrusaSlicerFDMPrintProfileType | None = (
        "P1P Standard - 0.20mm"
    )
    printer_profile: str | PrusaSlicerFDMPrinterProfileType | None = (
        "Bambu Lab P1P"
    )

    fff_options: PrusaSlicerFFFOptions | None = None


class PSSLASlicerSettings(PSSlicerSettings):
    material_profile: str | PrusaSlicerSLAMaterialProfileType | None = (
        "Generic Resin @M7 MAX 0.05"
    )
    print_profile: str | PrusaSlicerSLAPrintProfileType | None = (
        "0.05 Normal @ANYCUBIC M7 MAX"
    )
    printer_profile: str | PrusaSlicerSLAPrinterProfileType | None = (
        "Anycubic M7 Max"
    )

    sla_options: PrusaSlicerSLAOptions | None = None

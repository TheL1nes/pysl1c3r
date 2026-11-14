# Generated from bundled profiles by scripts/prusaslicer/generate_core_one_profiles.
from typing import Literal

__all__ = [
    "PrusaSlicerFDMMaterialProfileType",
    "PrusaSlicerFDMPrintProfileType",
    "PrusaSlicerFDMPrinterProfileType",
    "PrusaSlicerSLAMaterialProfileType",
    "PrusaSlicerSLAPrintProfileType",
    "PrusaSlicerSLAPrinterProfileType",
]

type PrusaSlicerFDMPrinterProfileType = Literal[
    "Bambu Lab P1P",
    "Bambu Lab P1P w Bed Leveling",
    "Prusa CORE One 0.4 nozzle",
]

type PrusaSlicerFDMPrintProfileType = Literal[
    "0.20mm SPEED @COREONE 0.4",
    "P1P Decor - 0.10mm",
    "P1P Decor - 0.15mm",
    "P1P Standard - 0.10mm",
    "P1P Standard - 0.15mm",
    "P1P Standard - 0.20mm",
    "P1P Standard - 0.28mm",
    "P1P Strong - 0.20mm",
    "P1P Strong - 0.28mm",
]

type PrusaSlicerFDMMaterialProfileType = Literal[
    "Bambu ABS",
    "Bambu PC",
    "Bambu PLA",
    "Bambu TPU",
    "Prusament PLA @COREONE",
]

type PrusaSlicerSLAPrinterProfileType = Literal["Anycubic M7 Max",]

type PrusaSlicerSLAPrintProfileType = Literal["0.05 Normal @ANYCUBIC M7 MAX",]

type PrusaSlicerSLAMaterialProfileType = Literal["Generic Resin @M7 MAX 0.05",]

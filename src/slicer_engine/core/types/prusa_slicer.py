from typing import Literal

__all__ = [
    "PrusaSlicerFDMConfigType",
    "PrusaSlicerFDMMaterialProfileType",
    "PrusaSlicerFDMPrintProfileType",
    "PrusaSlicerFDMPrinterProfileType",
]


type PrusaSlicerFDMConfigType = Literal["bambu-lab-p1p-bundle",]

type PrusaSlicerFDMPrinterProfileType = Literal[
    "Bambu Lab P1P",
    "Bambu Lab P1P w Bed Levelling",
]

type PrusaSlicerFDMPrintProfileType = Literal[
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
]

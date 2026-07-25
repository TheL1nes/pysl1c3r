from typing import Literal

from pydantic import Field

from slicer_engine.core import (
    BaseSlicerSettings,
    OrcaSlicerProfileEnum,
)
from slicer_engine.core.types import (
    OrcaSlicerBBLFilamentProfileType,
    OrcaSlicerBBLPrinterProfileType,
    OrcaSlicerBBLProcessProfileType,
    OrcaSlicerElegooFilamentProfileType,
    OrcaSlicerElegooPrinterProfileType,
    OrcaSlicerElegooProcessProfileType,
    OrcaSlicerPrusaFilemantProfileType,
    OrcaSlicerPrusaPrinterProfileType,
    OrcaSlicerPrusaProcessProfileType,
)

from .mixin import BaseOrcaSlicerSettings

__all__ = [
    "OrcaSlicerBBLSlicerSettings",
    "OrcaSlicerElegooSlicerSettings",
    "OrcaSlicerPrusaSlicerSettings",
    "OrcaSlicerSlicerSettingsType",
]


class OrcaSlicerBBLSlicerSettings(
    BaseSlicerSettings,
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerBBLPrinterProfileType,
        OrcaSlicerBBLFilamentProfileType,
        OrcaSlicerBBLProcessProfileType,
    ],
):
    profile: Literal[OrcaSlicerProfileEnum.BBL] = OrcaSlicerProfileEnum.BBL  # pyright: ignore[reportIncompatibleVariableOverride]
    printer: OrcaSlicerBBLPrinterProfileType = "Bambu Lab X1 0.4 nozzle"  # pyright: ignore[reportIncompatibleVariableOverride]
    filaments: list[OrcaSlicerBBLFilamentProfileType] = Field(  # pyright: ignore[reportIncompatibleVariableOverride]
        default_factory=lambda: ["Bambu PLA Basic @BBL X1C"], min_length=1
    )
    process: OrcaSlicerBBLProcessProfileType = "0.20mm Standard @BBL X1C"  # pyright: ignore[reportIncompatibleVariableOverride]


class OrcaSlicerElegooSlicerSettings(
    BaseSlicerSettings,
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerElegooPrinterProfileType,
        OrcaSlicerElegooFilamentProfileType,
        OrcaSlicerElegooProcessProfileType,
    ],
):
    profile: Literal[OrcaSlicerProfileEnum.ELEGOO] = (  # pyright: ignore[reportIncompatibleVariableOverride]
        OrcaSlicerProfileEnum.ELEGOO
    )

    printer: OrcaSlicerElegooPrinterProfileType = (  # pyright: ignore[reportIncompatibleVariableOverride]
        "Elegoo OrangeStorm Giga 0.4 nozzle"
    )
    filaments: list[OrcaSlicerElegooFilamentProfileType] = Field(  # pyright: ignore[reportIncompatibleVariableOverride]
        default_factory=lambda: ["Elegoo PLA @Elegoo Giga"], min_length=1
    )
    process: OrcaSlicerElegooProcessProfileType = (  # pyright: ignore[reportIncompatibleVariableOverride]
        "0.20mm Standard @Elegoo Giga 0.4 nozzle"
    )


class OrcaSlicerPrusaSlicerSettings(
    BaseSlicerSettings,
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerPrusaPrinterProfileType,
        OrcaSlicerPrusaFilemantProfileType,
        OrcaSlicerPrusaProcessProfileType,
    ],
):
    profile: Literal[OrcaSlicerProfileEnum.PRUSA] = OrcaSlicerProfileEnum.PRUSA  # pyright: ignore[reportIncompatibleVariableOverride]

    printer: OrcaSlicerPrusaPrinterProfileType = "Prusa MK4 0.4 nozzle"  # pyright: ignore[reportIncompatibleVariableOverride]
    filaments: list[OrcaSlicerPrusaFilemantProfileType] = Field(  # pyright: ignore[reportIncompatibleVariableOverride]
        default_factory=lambda: ["Prusa Generic PLA @MK4"], min_length=1
    )
    process: OrcaSlicerPrusaProcessProfileType = "0.20mm Standard @MK4"  # pyright: ignore[reportIncompatibleVariableOverride]


type OrcaSlicerSlicerSettingsType = (
    OrcaSlicerBBLSlicerSettings
    | OrcaSlicerElegooSlicerSettings
    | OrcaSlicerPrusaSlicerSettings
)

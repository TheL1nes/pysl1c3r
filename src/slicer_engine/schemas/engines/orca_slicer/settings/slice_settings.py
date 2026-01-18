from typing import Literal

from pydantic import Field

from slicer_engine.core import (
    BaseSliceSettings,
    OrcaSlicerProfileEnum,
)
from slicer_engine.core.types import (
    OrcaSlcierBBLFilamentProfileType,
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
    "OrcaSlicerBBLSliceSettings",
    "OrcaSlicerElegooSliceSettings",
    "OrcaSlicerPrusaSliceSettings",
    "OrcaSlicerSliceSettingsType",
]


class OrcaSlicerBBLSliceSettings(
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerBBLPrinterProfileType,
        OrcaSlcierBBLFilamentProfileType,
        OrcaSlicerBBLProcessProfileType,
    ],
    BaseSliceSettings,
):
    profile: Literal[OrcaSlicerProfileEnum.BBL] = OrcaSlicerProfileEnum.BBL  # pyright: ignore[reportIncompatibleVariableOverride]
    printer: OrcaSlicerBBLPrinterProfileType | None = None
    filaments: list[OrcaSlcierBBLFilamentProfileType] | None = Field(
        default=None, min_length=1
    )
    process: OrcaSlicerBBLProcessProfileType | None = None


class OrcaSlicerElegooSliceSettings(
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerElegooPrinterProfileType,
        OrcaSlicerElegooFilamentProfileType,
        OrcaSlicerElegooProcessProfileType,
    ],
    BaseSliceSettings,
):
    profile: Literal[OrcaSlicerProfileEnum.ELEGOO] = (  # pyright: ignore[reportIncompatibleVariableOverride]
        OrcaSlicerProfileEnum.ELEGOO
    )

    printer: OrcaSlicerElegooPrinterProfileType | None = None
    filaments: list[OrcaSlicerElegooFilamentProfileType] | None = Field(
        default=None, min_length=1
    )
    process: OrcaSlicerElegooProcessProfileType | None = None


class OrcaSlicerPrusaSliceSettings(
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        OrcaSlicerPrusaPrinterProfileType,
        OrcaSlicerPrusaFilemantProfileType,
        OrcaSlicerPrusaProcessProfileType,
    ],
    BaseSliceSettings,
):
    profile: Literal[OrcaSlicerProfileEnum.PRUSA] = OrcaSlicerProfileEnum.PRUSA  # pyright: ignore[reportIncompatibleVariableOverride]

    printer: OrcaSlicerPrusaPrinterProfileType | None = None
    filaments: list[OrcaSlicerPrusaFilemantProfileType] | None = Field(
        default=None, min_length=1
    )
    process: OrcaSlicerPrusaProcessProfileType | None = None


type OrcaSlicerSliceSettingsType = (
    OrcaSlicerBBLSliceSettings
    | OrcaSlicerElegooSliceSettings
    | OrcaSlicerPrusaSliceSettings
)

from typing import Literal, Self

from pydantic import Field, model_validator

from pysl1c3r.core import (
    BaseSliceSettings,
    OrcaSlicerProfileEnum,
)
from pysl1c3r.core.catalog import CatalogPrinter
from pysl1c3r.core.types import (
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
from pysl1c3r.core.types.catalog_profiles import CatalogFilament, CatalogProcess

from .mixin import BaseOrcaSlicerSettings

__all__ = [
    "OrcaCatalogSliceSettings",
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


class OrcaCatalogSliceSettings(
    BaseOrcaSlicerSettings[
        OrcaSlicerProfileEnum,
        CatalogPrinter,
        CatalogFilament,
        CatalogProcess,
    ],
    BaseSliceSettings,
):
    @model_validator(mode="after")
    def check_catalog_printer(self) -> Self:
        if not self.printer or self.profile is not None:
            raise ValueError(
                "Select a catalog printer without a profile family"
            )
        return self


type OrcaSlicerSliceSettingsType = (
    OrcaSlicerBBLSliceSettings
    | OrcaSlicerElegooSliceSettings
    | OrcaSlicerPrusaSliceSettings
    | OrcaCatalogSliceSettings
)

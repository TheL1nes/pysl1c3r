from typing import Annotated, ClassVar, Literal

from pydantic import ConfigDict, DirectoryPath, Field

from pysl1c3r import core
from pysl1c3r.core.catalog import ORCA, PRUSA, registered
from pysl1c3r.schemas.engines.dragonfruit.profiles import DragonfruitPrinter

__all__ = [
    "AutoSliceSettings",
    "AutoSlicerSettings",
    "DragonfruitPrinter",
    "MaterialProfile",
    "PrinterProfile",
    "ProcessProfile",
    "Technology",
]

type Technology = Literal["fdm", "sla"]

type PrinterProfile = (
    core.OrcaSlicerBBLPrinterProfileType
    | core.OrcaSlicerElegooPrinterProfileType
    | core.OrcaSlicerPrusaPrinterProfileType
    | core.PrusaSlicerFDMPrinterProfileType
    | core.PrusaSlicerSLAPrinterProfileType
    | DragonfruitPrinter
    | Annotated[
        str, registered(ORCA["machine"], PRUSA["printer"], PRUSA["sla_printer"])
    ]
)
type MaterialProfile = (
    core.OrcaSlcierBBLFilamentProfileType
    | core.OrcaSlicerElegooFilamentProfileType
    | core.OrcaSlicerPrusaFilemantProfileType
    | core.PrusaSlicerFDMMaterialProfileType
    | core.PrusaSlicerSLAMaterialProfileType
    | Annotated[
        str,
        registered(ORCA["filament"], PRUSA["filament"], PRUSA["sla_material"]),
    ]
)
type ProcessProfile = (
    core.OrcaSlicerBBLProcessProfileType
    | core.OrcaSlicerElegooProcessProfileType
    | core.OrcaSlicerPrusaProcessProfileType
    | core.PrusaSlicerFDMPrintProfileType
    | core.PrusaSlicerSLAPrintProfileType
    | Annotated[
        str, registered(ORCA["process"], PRUSA["print"], PRUSA["sla_print"])
    ]
)


class AutoSlicerSettings(core.BaseSlicerSettings):
    technology: Technology | None = None
    printer: PrinterProfile | None = None


class AutoSliceSettings(core.BaseSliceSettings):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", allow_inf_nan=False
    )

    layer_height_mm: float | None = Field(default=None, gt=0, le=1)
    infill_density_percent: int | None = Field(default=None, ge=0, le=100)
    perimeters: int | None = Field(default=None, ge=1)
    supports: bool | None = None
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    output_directory: DirectoryPath | None = None
    material_profile: MaterialProfile | None = None
    process_profile: ProcessProfile | None = None

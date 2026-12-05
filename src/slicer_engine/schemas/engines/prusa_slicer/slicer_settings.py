from pydantic import Field

from slicer_engine.core import (
    BaseSlicerSettings,
    PrusaSlicerFDMMaterialProfileType,
    PrusaSlicerFDMPrinterProfileType,
    PrusaSlicerFDMPrintProfileType,
    PrusaSlicerSLAMaterialProfileType,
    PrusaSlicerSLAPrinterProfileType,
    PrusaSlicerSLAPrintProfileType,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    AdvancedOptions,
    BedMiscOptions,
    CoolingMiscOptions,
    ExtrudersOptions,
    ExtrusionWidthOptions,
    FilamentMiscOptions,
    FirstLayerMiscOptions,
    FuzzySkinOptions,
    GcodeMiscOptions,
    InfillOptions,
    IroningOptions,
    LayersAndPerimetersOptions,
    MachineLimitsOptions,
    MiscOptions,
    RetractMiscOptions,
    SkirtAndBrimOptions,
    SpeedOptions,
    SupportMaterialOptions,
    TravelMiscOptions,
    WipeOptions,
    WipeTowerMiscTowerOptions,
)

from .input import PrintOptions
from .options import TransformOptions

__all__ = ["PSFDMSlicerSettings", "PSSLASlicerSettings", "PSSlicerSettings"]


class PSSlicerSettings(BaseSlicerSettings):
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    options: PrintOptions | None = None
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

    advanced_options: AdvancedOptions | None = None
    bed_misc_options: BedMiscOptions | None = None
    cooling_misc_options: CoolingMiscOptions | None = None
    extruders_options: ExtrudersOptions | None = None
    extrusion_width_options: ExtrusionWidthOptions | None = None
    filament_misc_options: FilamentMiscOptions | None = None
    first_layer_misc_options: FirstLayerMiscOptions | None = None
    fuzzy_skin_options: FuzzySkinOptions | None = None
    gcode_misc_options: GcodeMiscOptions | None = None
    infill_options: InfillOptions | None = None
    ironing_options: IroningOptions | None = None
    layers_and_perimeters_options: LayersAndPerimetersOptions | None = None
    machine_limits_options: MachineLimitsOptions | None = None
    misc_options: MiscOptions | None = None
    retract_misc_options: RetractMiscOptions | None = None
    skirt_and_brim_options: SkirtAndBrimOptions | None = None
    speed_options: SpeedOptions | None = None
    support_material: SupportMaterialOptions | None = None
    travel_misc_options: TravelMiscOptions | None = None
    wipe_options: WipeOptions | None = None
    wipe_tower_misc_options: WipeTowerMiscTowerOptions | None = None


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

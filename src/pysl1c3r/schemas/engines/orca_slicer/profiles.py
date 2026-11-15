from .input import PrintOptions
from .settings import OrcaSlicerPrusaSliceSettings

__all__ = ["core_one_prusament_pla"]


def core_one_prusament_pla() -> OrcaSlicerPrusaSliceSettings:
    return OrcaSlicerPrusaSliceSettings(
        printer="Prusa CORE One 0.4 nozzle",
        process="0.20mm SPEED @CORE One 0.4",
        filaments=["Prusament PLA @CORE One"],
        options=PrintOptions(curr_bed_type="High Temp Plate"),
    )

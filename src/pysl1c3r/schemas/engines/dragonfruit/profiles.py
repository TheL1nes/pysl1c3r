from typing import Literal

from pydantic import validate_call

from .settings import DragonfruitSlicerSettings

__all__ = ["DragonfruitPrinter", "get_printer_settings"]

type DragonfruitPrinter = Literal["photon_mono_m7_max", "sonic_mega_8k_v2"]


@validate_call
def get_printer_settings(
    printer: DragonfruitPrinter,
    settings: DragonfruitSlicerSettings,
) -> DragonfruitSlicerSettings:
    if printer == "photon_mono_m7_max":
        return settings.model_copy(
            update={
                "build_width_mm": 298,
                "build_depth_mm": 164,
                "build_height_mm": 300,
                "layer_height_mm": 0.05,
                "exposure_time_s": 2,
                "bottom_exposure_time_s": 30,
                "bottom_layer_count": 5,
                "lift_distance_mm": 8,
                "lift_speed_mm_min": 360,
                "retract_speed_mm_min": 360,
            }
        )
    return settings.model_copy(
        update={
            "build_width_mm": 330.24,
            "build_depth_mm": 185.76,
            "build_height_mm": 400,
        }
    )

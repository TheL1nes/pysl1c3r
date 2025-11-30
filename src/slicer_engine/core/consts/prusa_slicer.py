import os
from enum import Enum
from pathlib import Path

__all__ = [
    "MAP_ID_TO_PRUSA_SLICER_FDM_STATUS",
    "PATH_TO_PRUSA_SCLIER_FDM_DATADIR",
    "PATH_TO_PRUSA_SLICER_CONFIGS",
    "PRUSA_SLICER_ALLOWED_MESH_FILES",
    "PRUSA_SLICER_GCODE_RESULT_TO_TOML",
    "PRUSA_SLICER_NONE",
    "PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO",
    "REGEX_PRUSA_SLICER_STATUS_CODE",
    "PrusaSlicerFDMStatusEnum",
]


class PrusaSlicerFDMStatusEnum(Enum):
    SLICING_STARTED = 0
    PROCESSING_TRIANGULATED_MESH = 10
    GENERATING_PERIMETERS = 20
    PREPARING_INFILL = 30
    MAKING_INFILL = 45
    SEARCHING_SUPPORT_SPOTS = 65
    ALERT_IF_SUPPORTS_NEEDED = 69
    CALCULATING_OVERHANGING_PERIMETERS = 89
    GENERATING_SKIRT_AND_BRIM = 88
    EXPORTING_GCODE_TO = 90
    SLICING_RESULT_EXPORTED = 100


MAP_ID_TO_PRUSA_SLICER_FDM_STATUS = {
    x.value: x for x in PrusaSlicerFDMStatusEnum
}

PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO = "Slicing result exported to"

REGEX_PRUSA_SLICER_STATUS_CODE = r"^(\d*) => (\w|\s|[\-\/\.\(\)])*$"


PRUSA_SLICER_GCODE_RESULT_TO_TOML = {
    "estimated first layer printing time (normal mode)": "estimated_first_layer_printing_time_normal_mode",
    "estimated printing time (normal mode)": "estimated_printing_time_normal_mode",
    "total filament used for wipe tower [g]": "total_filament_used_for_wipe_tower_g",
    "total filament cost": "total_filament_cost",
    "total filament used [g]": "total_filament_used_g",
    "filament used [cm3]": "filament_used_cm3",
    "filament used [mm]": "filament_used_mm",
    "filament used [g]": "filament_used_g",
    "filament cost": "filament_cost_value",
}

PRUSA_SLICER_ALLOWED_MESH_FILES = [".stl", ".obj", ".3mf", ".step", ".stp"]

PATH_TO_PRUSA_SLICER_CONFIGS = Path(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "resources"
)

PATH_TO_PRUSA_SCLIER_FDM_DATADIR = Path(
    PATH_TO_PRUSA_SLICER_CONFIGS,
    "prusa_slicer_fdm_datadir",
)

PRUSA_SLICER_NONE = "nil"

from enum import StrEnum

from pysl1c3r.core.types.core import ConstType

__all__ = [
    "COMMON_ALLOWED_MESH_FILES",
    "C_PLUS_PLUS_NIL",
    "GCODE_3MF_SUFFIX",
    "GCODE_RESULT_TO_TOML",
    "NONE_PYTHON_STR",
    "NONE_STR",
    "OBJ_SUFFIX",
    "REGEX_TOML_LABEL_KEY",
    "STEP_SUFFIXES",
    "STL_SUFFIX",
    "STR_NONE_VALUES",
    "STR_NONE_VALUES",
    "THREE_MF_EXTENSION",
    "PrintTechnology",
]


class PrintTechnology(StrEnum):
    FDM = "fdm"
    SLA = "sla"


STL_SUFFIX = ".stl"
OBJ_SUFFIX = ".obj"
THREE_MF_EXTENSION = ".3mf"
GCODE_3MF_SUFFIX = ".gcode" + THREE_MF_EXTENSION
STEP_SUFFIXES = frozenset({".step", ".stp"})


COMMON_ALLOWED_MESH_FILES: ConstType[list[str]] = [
    STL_SUFFIX,
    OBJ_SUFFIX,
    THREE_MF_EXTENSION,
    *sorted(STEP_SUFFIXES),
]


REGEX_TOML_LABEL_KEY: ConstType[str] = r"\[\"(.*)\"\]"

GCODE_RESULT_TO_TOML: ConstType[dict[str, str]] = {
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

C_PLUS_PLUS_NIL: ConstType[str] = "nil"
NONE_STR: ConstType[str] = "none"
NONE_PYTHON_STR: ConstType[str] = "None"

STR_NONE_VALUES: ConstType[tuple[str, ...]] = (
    C_PLUS_PLUS_NIL,
    NONE_STR,
    NONE_PYTHON_STR,
)

from enum import Enum
from pathlib import Path

from slicer_engine.core.types.core import ConstType

from .core import PATH_TO_RESOURCES

__all__ = [
    "MAP_ID_TO_PRUSA_SLICER_FDM_STATUS",
    "MAP_ID_TO_PRUSA_SLICER_SLA_STATUS",
    "PATH_TO_PRUSA_SLICER_FDM_DATADIR",
    "PATH_TO_PRUSA_SLICER_SLA_DATADIR",
    "PRUSA_CONFIG_DEF_PATH",
    "PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO",
    "REGEX_PRUSA_SLICER_SLA_STATUS_CODE",
    "REGEX_PRUSA_SLICER_STATUS_CODE",
    "PrusaSlicerFDMStatusEnum",
    "PrusaSlicerSLAStatusEnum",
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


MAP_ID_TO_PRUSA_SLICER_FDM_STATUS: ConstType[
    dict[int, PrusaSlicerFDMStatusEnum]
] = {x.value: x for x in PrusaSlicerFDMStatusEnum}


PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO = "Slicing result exported to"


class PrusaSlicerSLAStatusEnum(Enum):
    SLICING_STARTED = (
        "Slicing started",
        0,
    )
    ASSEMBLING_MODEL_FROM_PARTS = (
        "Assembling model from parts",
        0,
    )
    HOLLOWING_MODEL = (
        "Hollowing model",
        9,
    )
    DRILLING_HOLES_INTO_MODEL = (
        "Drilling holes into model.",
        18,
    )
    SLICING_MODEL = (
        "Slicing model",
        27,
    )
    GENERATING_SUPPORT_POINTS = ("Generating support points", 36, 46)
    GENERATING_SUPPORT_TREE = ("Generating support tree", 46, 55)
    GENERATING_PAD = (
        "Generating pad",
        55,
    )
    SLICING_SUPPORTS = (
        "Slicing supports",
        55,
    )
    MERGING_SLICES_AND_CALCULATING_STATISTICS = (
        "Merging slices and calculating statistics",
        70,
    )
    RASTERIZING_LAYERS = ("Rasterizing layers", 73, 100)
    SLICING_DONE = (
        "Slicing done",
        100,
    )
    SLICING_RESULT_EXPORTED = (
        PRUSA_SLICER_SLICING_RESULT_EXPORTED_TO,
        100,
    )


MAP_ID_TO_PRUSA_SLICER_SLA_STATUS: ConstType[
    dict[tuple[str, int], PrusaSlicerSLAStatusEnum]
] = {}

for enum_value in PrusaSlicerSLAStatusEnum:
    if len(enum_value.value) == 3:
        MAP_ID_TO_PRUSA_SLICER_SLA_STATUS.update(
            {
                (enum_value.value[0], x): enum_value
                for x in range(enum_value.value[1], enum_value.value[2] + 1)
            }
        )
    else:
        MAP_ID_TO_PRUSA_SLICER_SLA_STATUS.update({enum_value.value: enum_value})


REGEX_PRUSA_SLICER_STATUS_CODE: ConstType[str] = (
    r"^(\d*) => (\w|\s|[\-\/\.\(\)])*$"
)
REGEX_PRUSA_SLICER_SLA_STATUS_CODE: ConstType[str] = r"^(\d*)\% => (.*)$"


PATH_TO_PRUSA_SLICER_FDM_DATADIR: ConstType[Path] = Path(
    PATH_TO_RESOURCES,
    "prusa_slicer_fdm_datadir",
)

PATH_TO_PRUSA_SLICER_SLA_DATADIR: ConstType[Path] = Path(
    PATH_TO_RESOURCES,
    "prusa_slicer_sla_datadir",
)


PRUSA_CONFIG_DEF_PATH: ConstType[Path] = Path(
    PATH_TO_RESOURCES,
    "prusa_config_def",
)

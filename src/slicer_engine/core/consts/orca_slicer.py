from enum import Enum
from pathlib import Path

from slicer_engine.core.types.core import ConstType

from .core import PATH_TO_RESOURCES

__all__ = [
    "MAP_ORCA_SLICER_COMMENT_TO_STATUS",
    "ORCA_SLICER_DATADIR_PATH",
    "ORCA_SLICER_LINES_TO_SKIP",
    "ORCA_SLICER_SYSTEM_PATH",
    "REGEX_ORCA_SLICER_EXPORTED_GCODE",
    "REGEX_ORCA_SLICER_LOG_INFO",
    "REGEX_ORCA_SLICER_MODEL_PRINTING_TIME",
    "OrcaSlicerFDMRunStatusEnum",
    "OrcaSlicerGCodeBlockEnum",
    "OrcaSlicerProfileEnum",
]


ORCA_SLICER_DATADIR_PATH: ConstType[Path] = Path(
    PATH_TO_RESOURCES,
    "orca_slicer_datadir",
)

ORCA_SLICER_SYSTEM_PATH: ConstType[Path] = Path(
    ORCA_SLICER_DATADIR_PATH,
    "system",
)


class OrcaSlicerProfileEnum(str, Enum):
    BBL = "BBL"
    ELEGOO = "Elegoo"
    PRUSA = "Prusa"


REGEX_ORCA_SLICER_LOG_INFO = r"^\[(.*)\] \[(.*)\] \[(.*)\][ ]{0,}(.*)$"

REGEX_ORCA_SLICER_EXPORTED_GCODE = (
    r"^rename_file from (.*) to (.*) successfully$"
)

REGEX_ORCA_SLICER_MODEL_PRINTING_TIME = (
    r"^model printing time: (.*); total estimated time: (.*)$"
)


class OrcaSlicerFDMRunStatusEnum(str, Enum):
    PROCESS_STARTED = "PROCESS STARTED"
    SLICING_STARTED = "Starting the slicing process"
    SLICING_VOLUMES = "Slicing volumes"
    MAKE_OVERHANG_PRINTABLE = "Make overhang printable"
    GENERATING_WALLS = "Generating walls"
    DETECTING_SOLID_SURFACES = "Detecting solid surfaces"
    PREPARING_FILL_SUFACES = "Preparing fill surfaces"
    DISCOVERING_VERTICAL_SHELLS = "Discovering vertical shells"
    PROCESSING_EXTERNAL_SURFACES = "Processing external surfaces"
    BRIDGE_OVER_INFILL = (
        "Bridge over infill - Directions and expanded surfaces computed"
    )
    SLICING_PROCESS_FINISHED = "Slicing process finished"
    EXPORTING_GCODE_TO = "Exporting G-code finished"
    SLICING_RESULT_EXPORTED = "Slicing result exported"


MAP_ORCA_SLICER_COMMENT_TO_STATUS = {
    x.value: x
    for x in OrcaSlicerFDMRunStatusEnum
    if x != OrcaSlicerFDMRunStatusEnum.PROCESS_STARTED
}


class OrcaSlicerGCodeBlockEnum(str, Enum):
    HEADER_BLOCK_START = "HEADER_BLOCK_START"
    HEADER_BLOCK_END = "HEADER_BLOCK_END"
    CONFIG_BLOCK_START = "CONFIG_BLOCK_START"
    CONFIG_BLOCK_END = "CONFIG_BLOCK_END"
    EXECUTABLE_BLOCK_START = "EXECUTABLE_BLOCK_START"
    EXECUTABLE_BLOCK_END = "EXECUTABLE_BLOCK_END"


ORCA_SLICER_LINES_TO_SKIP = list(x.value for x in OrcaSlicerGCodeBlockEnum)

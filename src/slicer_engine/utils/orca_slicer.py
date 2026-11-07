from pathlib import Path
from typing import Any

from slicer_engine.core import (
    ORCA_SLICER_LINES_TO_SKIP,
    OrcaSlicerGCodeBlockEnum,
)

from .files import change_slicer_line_to_toml, reverse_readline

__all__ = [
    "get_orca_slicer_toml_slicer_infomation_from_gcode",
]


def get_orca_slicer_toml_slicer_infomation_from_gcode(
    filename: Path | str,
):
    toml_result: dict[str, Any] = {}
    with open(filename, encoding="utf8") as plate_file:
        for line in plate_file:
            line_with_removedprefix = line.removeprefix("; ").strip()

            if (
                line_with_removedprefix
                == OrcaSlicerGCodeBlockEnum.EXECUTABLE_BLOCK_START.value
            ):
                break
            elif (
                not line or line_with_removedprefix in ORCA_SLICER_LINES_TO_SKIP
            ):
                continue
            elif toml_line := change_slicer_line_to_toml(line):
                toml_result.update(toml_line)

    for line in reverse_readline(filename):
        line_with_removedprefix = line.removeprefix("; ").strip()
        if (
            line_with_removedprefix
            == OrcaSlicerGCodeBlockEnum.EXECUTABLE_BLOCK_END.value
        ):
            break
        elif line and (toml_line := change_slicer_line_to_toml(line)):
            toml_result.update(toml_line)
    return toml_result

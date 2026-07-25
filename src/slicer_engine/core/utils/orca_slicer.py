import json
from functools import cache
from pathlib import Path
from typing import Any

from slicer_engine.core.consts import (
    ORCA_SLICER_NON_FATAL_STDERR_PATTERNS,
    ORCA_SLICER_SYSTEM_PATH,
    OrcaSlicerProfileEnum,
)
from slicer_engine.core.schema import OrcaSlicerSystemFileData

__all__ = [
    "generate_inherits_system_file",
    "get_orca_slicer_system_files",
    "strip_non_fatal_stderr",
]


def strip_non_fatal_stderr(stderr: str) -> str:
    remaining = [
        line
        for line in stderr.splitlines()
        if line.strip()
        and not any(
            pattern in line for pattern in ORCA_SLICER_NON_FATAL_STDERR_PATTERNS
        )
    ]
    return "\n".join(remaining).strip()


@cache
def get_orca_slicer_system_files() -> dict[
    OrcaSlicerProfileEnum, OrcaSlicerSystemFileData
]:
    return {
        x: OrcaSlicerSystemFileData.model_validate_json(
            Path(ORCA_SLICER_SYSTEM_PATH, x.value + ".json").open().read()
        )
        for x in OrcaSlicerProfileEnum
    }


def generate_inherits_system_file(
    base_path: Path, system_file: Path, map_name_sub_path: dict[str, Path]
) -> dict[str, Any]:
    root_data: dict[str, Any] = json.load(Path(base_path, system_file).open())
    parent_data: dict[str, Any] = (
        generate_inherits_system_file(
            base_path, map_name_sub_path[parent_name], map_name_sub_path
        )
        if (parent_name := root_data.get("inherits"))
        else {}
    )
    parent_data.update(root_data)
    if parent_data.get("inherits"):
        parent_data.pop("inherits")
    return parent_data

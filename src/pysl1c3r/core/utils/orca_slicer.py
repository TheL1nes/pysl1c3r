import json
from functools import cache
from pathlib import Path
from typing import Any

from pysl1c3r.core.catalog import ORCA, Data, preset
from pysl1c3r.core.consts import (
    ORCA_SLICER_SYSTEM_PATH,
    OrcaSlicerProfileEnum,
)
from pysl1c3r.core.schema import OrcaSlicerSystemFileData

__all__ = [
    "generate_inherits_system_file",
    "get_orca_slicer_system_files",
    "orca_profile",
]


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


def orca_profile(
    family: OrcaSlicerProfileEnum | None,
    printer: str,
    kind: str,
    name: str,
    base_path: Path = ORCA_SLICER_SYSTEM_PATH,
) -> Data:
    if family is None:
        return preset("orca", ORCA["machine"][printer], kind, name)
    system = get_orca_slicer_system_files()[family]
    if kind == "machine":
        paths = system.map_name_machine_path
    elif kind == "process":
        paths = system.map_name_process_path
    else:
        paths = system.map_name_filament_path
    return generate_inherits_system_file(
        base_path / family.value, paths[name], paths
    )

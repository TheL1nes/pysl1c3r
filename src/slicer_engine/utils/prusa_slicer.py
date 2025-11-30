import asyncio
import os
import tomllib
from pathlib import Path

from slicer_engine.core import (
    PRUSA_SLICER_GCODE_RESULT_TO_TOML,
    BasePrusaSlicerSchema,
)

from .files import reverse_readline

__all__ = [
    "generate_cli_args_for_prusa_slicer",
    "get_toml_slicer_infomation_from_gcode",
]


def generate_cli_args_for_prusa_slicer(*args: BasePrusaSlicerSchema | Path):
    options = list(x for x in args if isinstance(x, BasePrusaSlicerSchema))
    files = list(x for x in args if isinstance(x, Path))
    exists_files = list(
        os.path.abspath(x.as_posix()) for x in files if x.is_file()
    )
    if len(exists_files) != len(files):
        raise Exception(
            f"Not exists some files: {[x for x in files if not x.is_file()]}"
        )

    sorted_options = sorted(
        options, key=lambda x: x.params_priority_, reverse=False
    )
    list_of_args: list[str] = []

    for option in sorted_options:
        list_of_args.extend(option.convert_to_prusa_slicer_cli_args())

    return list_of_args + exists_files


async def get_toml_slicer_infomation_from_gcode(filename: Path | str):
    raw_ps_string = ""
    async for line in reverse_readline(filename):
        if line:
            if not line.startswith("; "):
                break
            splited_line = line.removeprefix("; ").split(" = ")
            key = splited_line[0]
            if key == "prusaslicer_config":
                continue
            if new_key := PRUSA_SLICER_GCODE_RESULT_TO_TOML.get(key):
                key = new_key
            value = (
                " = ".join(splited_line[1:])
                .removeprefix('"')
                .removesuffix('"')
                .replace('"', r"\"")
            )
            raw_ps_string += f'{key}="{value}"\n'
    return await asyncio.to_thread(tomllib.loads, raw_ps_string)

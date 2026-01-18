import asyncio
import tomllib
from pathlib import Path

from .files import change_slicer_line_to_toml, reverse_readline

__all__ = [
    "get_toml_slicer_infomation_from_gcode",
]


async def get_toml_slicer_infomation_from_gcode(filename: Path | str):
    raw_ps_string = ""
    async for line in reverse_readline(filename):
        if line:
            if not line.startswith("; "):
                break
            if (toml_line := await change_slicer_line_to_toml(line)) and (
                toml_kv := next(iter(toml_line.items()))
            ):
                raw_ps_string += f'{toml_kv[0]}="{toml_kv[1]}"\n'
    return await asyncio.to_thread(tomllib.loads, raw_ps_string)

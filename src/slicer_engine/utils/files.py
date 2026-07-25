import asyncio
import json
import re
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import uuid4

import aiofiles

from slicer_engine.core import (
    GCODE_RESULT_TO_TOML,
    REGEX_ORCA_SLICER_MODEL_PRINTING_TIME,
)

__all__ = [
    "change_slicer_line_to_toml",
    "reverse_readline",
    "save_json_temporary",
    "temporary_directory",
]


@asynccontextmanager
async def temporary_directory():
    context = await asyncio.to_thread(
        tempfile.TemporaryDirectory, ignore_cleanup_errors=True
    )
    try:
        yield context.name
    finally:
        await asyncio.to_thread(context.cleanup)


@asynccontextmanager
async def save_json_temporary(*dicts: dict[str, Any]):
    async with temporary_directory() as tmpdir:
        json_files: list[Path] = []
        for d in dicts:
            file_path = Path(tmpdir, uuid4().hex + ".json")
            async with aiofiles.open(file_path, "w") as f:
                await f.write(json.dumps(d, indent=4))
            json_files.append(file_path)

        yield tuple(json_files)


async def change_slicer_line_to_toml(line: str) -> dict[str, str] | None:
    if " = " in line:
        splited_line = line.removeprefix("; ").split(" = ")
        if nk := GCODE_RESULT_TO_TOML.get(splited_line[0]):
            key = nk
        else:
            key = (
                (splited_line[0].replace(" ", "_"))
                .replace("__", "_")
                .removesuffix("_")
                .lower()
            )
            if key == "prusaslicer_config":
                return

        value = (
            " = ".join(splited_line[1:])
            .removeprefix('"')
            .removesuffix('"')
            .replace('"', r"\"")
            .replace(r'\\"', '\\"')
            .strip()
        )
        return {key: value}
    elif ": " in line:
        line_without_prefix = line.removeprefix("; ")
        if result := re.findall(
            REGEX_ORCA_SLICER_MODEL_PRINTING_TIME, line_without_prefix
        ):
            return {
                "model_printing_time": result[0][0],
                "total_estimated_time": result[0][1],
            }
        splited_line = line_without_prefix.split(": ")
        if nk := GCODE_RESULT_TO_TOML.get(splited_line[0]):
            key = nk
        else:
            key = (
                (splited_line[0].replace(" ", "_"))
                .replace("__", "_")
                .removesuffix("_")
                .lower()
            )

        value = (
            ": ".join(splited_line[1:])
            .removeprefix('"')
            .removesuffix('"')
            .replace('"', r"\"")
            .replace(r'\\"', '\\"')
            .strip()
        )
        return {key: value}


async def reverse_readline(filename: Path | str, chunk_size=4096):
    """Generate the lines of a file in reverse order without loading it all."""
    async with aiofiles.open(filename, "rb") as f:
        await f.seek(0, 2)  # Move to end of file
        file_size = await f.tell()
        buffer = b""
        offset = 0

        while offset < file_size:
            read_size = min(chunk_size, file_size - offset)
            offset += read_size
            await f.seek(file_size - offset)
            chunk = await f.read(read_size)

            # Split by newline
            parts = chunk.split(b"\n")
            # The first part belongs to the previous buffer
            parts[-1] += buffer
            buffer = parts[0]

            for line in reversed(parts[1:]):
                yield line.decode("utf-8", errors="replace").rstrip("\r")

        # Emit the last line
        if buffer:
            yield buffer.decode("utf-8", errors="replace").rstrip("\r")

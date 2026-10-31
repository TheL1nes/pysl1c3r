from contextlib import asynccontextmanager
from pathlib import Path

import aiofiles.os
from aiofiles.tempfile import TemporaryDirectory

from slicer_engine.core import (
    DRAGONFRUIT_POSITIONS_FILE,
    DragonfruitSlicerError,
)
from slicer_engine.schemas.engines.dragonfruit import DragonfruitSlicerSettings
from slicer_engine.utils import run_exec

__all__ = ["mesh_input"]


@asynccontextmanager
async def mesh_input(
    file: Path,
    settings: DragonfruitSlicerSettings,
    *,
    directory: bool = False,
):
    positions = file.suffix.lower() == DRAGONFRUIT_POSITIONS_FILE.suffix
    if not positions and not directory:
        yield file.resolve()
        return
    async with TemporaryDirectory(prefix="dragonfruit-mesh-") as tmpdir:
        if positions:
            # Directory-based CLI commands require this canonical filename.
            await aiofiles.os.symlink(
                file.resolve(), Path(tmpdir) / DRAGONFRUIT_POSITIONS_FILE
            )
        else:
            status, stdout, stderr = await run_exec(
                settings.slicer_path,
                *settings.runtime_args,
                "mesh",
                "read-stl",
                str(file.resolve()),
                "-o",
                tmpdir,
            )
            if status != 0:
                raise DragonfruitSlicerError(
                    status, stderr or stdout, ["mesh", "read-stl"], {}
                )
        yield Path(tmpdir)

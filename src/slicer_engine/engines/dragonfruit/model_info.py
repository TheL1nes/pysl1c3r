import json

from pydantic import FilePath, validate_call

from slicer_engine.core import DragonfruitSlicerError
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitModelInformation,
    DragonfruitSlicerSettings,
)
from slicer_engine.utils import run_exec

from .mesh import mesh_input

__all__ = ["DragonfruitModelInfo"]


class DragonfruitModelInfo(
    BaseModelInfo[DragonfruitSlicerSettings, DragonfruitModelInformation]
):
    @validate_call
    async def info(self, *files: FilePath) -> list[DragonfruitModelInformation]:
        result: list[DragonfruitModelInformation] = []
        for file in files:
            async with mesh_input(file, self.slicer_settings) as input_path:
                status, stdout, stderr = await run_exec(
                    self.slicer_settings.slicer_path,
                    *self.slicer_settings.runtime_args,
                    "mesh",
                    "info",
                    str(input_path),
                    "--json",
                )
            if status != 0:
                raise DragonfruitSlicerError(
                    status, stderr or stdout, ["mesh", "info"], {}
                )
            result.append(
                DragonfruitModelInformation.model_validate(
                    {
                        **json.loads(stdout),
                        "filename": file.name,
                        "file_path": file.resolve(),
                    }
                )
            )
        return result

from pathlib import Path

from pydantic import FilePath, validate_call

from slicer_engine.core import (
    DRAGONFRUIT_PROJECT_SUFFIX,
    DragonfruitSlicerError,
)
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.schemas.engines.dragonfruit import DragonfruitSlicerSettings
from slicer_engine.utils import run_exec

from .mesh import mesh_input
from .model_validator import DragonfruitModelValidator

__all__ = ["DragonfruitProjectExporter"]


class DragonfruitProjectExporter(
    BaseProjectExporter[DragonfruitSlicerSettings, DragonfruitModelValidator]
):
    def __init__(
        self,
        *,
        slicer_settings: DragonfruitSlicerSettings,
        model_validator: DragonfruitModelValidator,
    ):
        super().__init__(slicer_settings=slicer_settings)
        self._model_validator = model_validator

    @validate_call
    async def export(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        await self._model_validator.validate(*files)
        output = output_file_path.resolve()
        if output.suffix.lower() != DRAGONFRUIT_PROJECT_SUFFIX:
            raise ValueError(
                f"DragonFruit project exports require a {DRAGONFRUIT_PROJECT_SUFFIX} output path"
            )
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        async with mesh_input(
            files[0], self.slicer_settings, directory=True
        ) as directory:
            status, stdout, stderr = await run_exec(
                self.slicer_settings.slicer_path,
                *self.slicer_settings.runtime_args,
                "mesh",
                "export-3mf",
                "-i",
                str(directory),
                "-o",
                str(output),
            )
            if status != 0:
                raise DragonfruitSlicerError(
                    status, stderr or stdout, ["mesh", "export-3mf"], {}
                )
        if not output.is_file():
            raise FileNotFoundError(output)
        return output

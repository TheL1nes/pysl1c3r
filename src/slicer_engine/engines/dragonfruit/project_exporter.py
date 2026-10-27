from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import FilePath, validate_call

from slicer_engine.core import DragonfruitSlicerError
from slicer_engine.engines.base import BaseProjectExporter
from slicer_engine.schemas.engines.dragonfruit import DragonfruitSlicerSettings
from slicer_engine.utils import run_exec

from .model_validator import DragonfruitModelValidator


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
        if output.suffix.lower() != ".3mf":
            raise ValueError(
                "DragonFruit project exports require a .3mf output path"
            )
        if not output.parent.is_dir():
            raise FileNotFoundError(output.parent)
        is_positions = files[0].name == "positions.bin"
        mesh_directory = (
            nullcontext(str(files[0].resolve().parent))
            if is_positions
            else TemporaryDirectory(prefix="dragonfruit-export-")
        )
        with mesh_directory as directory:
            if not is_positions:
                status, stdout, stderr = await run_exec(
                    self.slicer_settings.slicer_path,
                    *self.slicer_settings.runtime_args,
                    "mesh",
                    "read-stl",
                    str(files[0].resolve()),
                    "-o",
                    directory,
                )
                if status != 0:
                    raise DragonfruitSlicerError(
                        status, stderr or stdout, ["mesh", "read-stl"], {}
                    )
            status, stdout, stderr = await run_exec(
                self.slicer_settings.slicer_path,
                *self.slicer_settings.runtime_args,
                "mesh",
                "export-3mf",
                "-i",
                directory,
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

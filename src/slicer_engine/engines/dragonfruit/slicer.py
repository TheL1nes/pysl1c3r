from collections.abc import Sequence
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

from pydantic import DirectoryPath, FilePath, PositiveInt, validate_call

from slicer_engine.core import (
    DRAGONFRUIT_MESH_SUFFIX,
    DRAGONFRUIT_PREVIEW_SUFFIX,
    DragonfruitSlicerError,
)
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitEstimate,
    DragonfruitEstimateSettings,
    DragonfruitSliceResult,
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from slicer_engine.utils import generate_cli_args_for_slicer, run_exec

from .model_validator import DragonfruitModelValidator

__all__ = ["DragonfruitSlicerSlicer"]


class DragonfruitSlicerSlicer(
    BaseSlicer[
        DragonfruitSlicerSettings,
        DragonfruitSliceSettings,
        DragonfruitSliceResult,
        DragonfruitModelValidator,
    ]
):
    async def _before_slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> tuple[tuple[Path, ...], DragonfruitSliceSettings | None]:
        await self._model_validator.validate(
            *files, require_on_plate=settings is None or settings.job is None
        )
        return files, settings

    async def _slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> DragonfruitSliceResult:
        settings = settings or DragonfruitSliceSettings()
        settings = settings.model_copy(
            update={
                "output": settings.output
                or Path(gettempdir()) / f"dragonfruit-{uuid4().hex}.nanodlp"
            }
        )
        status, stdout, stderr = await run_exec(
            self.slicer_settings.slicer_path,
            *self.slicer_settings.runtime_args,
            "slice",
            "run",
            *generate_cli_args_for_slicer(settings, *files),
            "--json",
        )
        if status != 0:
            raise DragonfruitSlicerError(
                status, stderr or stdout, ["slice", "run"], {}
            )
        return DragonfruitSliceResult.model_validate_json(stdout)

    @validate_call
    async def estimate(
        self,
        *files: FilePath,
        settings: DragonfruitEstimateSettings | None = None,
        output_mesh: Path | None = None,
    ) -> DragonfruitEstimate:
        if not files:
            raise ValueError("At least one input file is required")
        settings = DragonfruitEstimateSettings.model_validate(
            {
                **self.slicer_settings.estimate_settings.model_dump(),
                **(settings.model_dump(exclude_unset=True) if settings else {}),
            }
        )
        output_args: list[str] = []
        if output_mesh is not None:
            if output_mesh.suffix.lower() != DRAGONFRUIT_MESH_SUFFIX:
                raise ValueError(
                    f"Prepared geometry requires an {DRAGONFRUIT_MESH_SUFFIX} output path"
                )
            if not output_mesh.parent.is_dir():
                raise FileNotFoundError(output_mesh.parent)
            if any(output_mesh.resolve() == file.resolve() for file in files):
                raise ValueError("output_mesh must differ from every input file")
            output_args = ["--output-mesh", str(output_mesh.resolve())]
        status, stdout, stderr = await run_exec(
            self.slicer_settings.slicer_path,
            *self.slicer_settings.runtime_args,
            "estimate",
            *generate_cli_args_for_slicer(*files),
            "--settings-json",
            settings.model_dump_json(),
            *output_args,
            "--json",
        )
        if status != 0:
            raise DragonfruitSlicerError(
                status, stderr or stdout, ["estimate"], {}
            )
        return DragonfruitEstimate.model_validate_json(stdout)

    @validate_call
    async def preview_layer(
        self, archive: FilePath, *, layer: int, output_file_path: Path
    ) -> FilePath:
        if layer < 1:
            raise ValueError("layer must be at least 1")
        output = output_file_path.resolve()
        status, stdout, stderr = await run_exec(
            self.slicer_settings.slicer_path,
            *self.slicer_settings.runtime_args,
            "slice",
            "preview-layer",
            str(archive.resolve()),
            "--layer",
            str(layer),
            "-o",
            str(output),
        )
        if status != 0:
            raise DragonfruitSlicerError(
                status, stderr or stdout, ["slice", "preview-layer"], {}
            )
        if not output.is_file():
            raise FileNotFoundError(output)
        return output

    @validate_call
    async def preview_layers(
        self,
        archive: FilePath,
        *,
        layers: Sequence[PositiveInt],
        output_directory: DirectoryPath,
    ) -> list[FilePath]:
        if not layers:
            raise ValueError("At least one layer is required")
        return [
            await self.preview_layer(
                archive,
                layer=layer,
                output_file_path=output_directory
                / f"{layer}{DRAGONFRUIT_PREVIEW_SUFFIX}",
            )
            for layer in layers
        ]

from collections.abc import Sequence
from pathlib import Path

from pydantic import FilePath

from slicer_engine.engines.base import BaseSLASlicerEngine
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitEstimate,
    DragonfruitEstimateSettings,
    DragonfruitModelInformation,
    DragonfruitSliceResult,
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from slicer_engine.utils import get_dragonfruit_slicer

from .model_info import DragonfruitModelInfo
from .model_validator import DragonfruitModelValidator
from .project_exporter import DragonfruitProjectExporter
from .slicer import DragonfruitSlicerSlicer

__all__ = ["DragonfruitSlicer", "DragonfruitSlicerSLA"]


class DragonfruitSlicer(
    BaseSLASlicerEngine[
        DragonfruitSlicerSettings,
        DragonfruitSliceSettings,
        DragonfruitSliceResult,
        DragonfruitModelInformation,
        DragonfruitEstimateSettings,
        DragonfruitEstimate,
    ]
):
    def __init__(
        self, *, slicer_settings: DragonfruitSlicerSettings | None = None
    ):
        super().__init__(
            slicer_settings=slicer_settings
            or DragonfruitSlicerSettings(slicer_path=get_dragonfruit_slicer())
        )
        self._model_info = DragonfruitModelInfo(
            slicer_settings=self.slicer_settings
        )
        model_validator = DragonfruitModelValidator(
            slicer_settings=self.slicer_settings, model_info=self._model_info
        )
        self._slicer = DragonfruitSlicerSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=model_validator,
        )
        self._project_exporter = DragonfruitProjectExporter(
            slicer_settings=self.slicer_settings,
            model_validator=model_validator,
        )

    async def slice(
        self, *files: Path, settings: DragonfruitSliceSettings | None = None
    ) -> DragonfruitSliceResult:
        return await self._slicer.slice(*files, settings=settings)

    async def estimate(
        self,
        *files: FilePath,
        settings: DragonfruitEstimateSettings | None = None,
        output_mesh: Path | None = None,
    ) -> DragonfruitEstimate:
        return await self._slicer.estimate(
            *files, settings=settings, output_mesh=output_mesh
        )

    async def info(self, *files: Path) -> list[DragonfruitModelInformation]:
        return await self._model_info.info(*files)

    async def export_project(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        return await self._project_exporter.export(
            *files, output_file_path=output_file_path
        )

    async def preview_layer(
        self, archive: FilePath, *, layer: int, output_file_path: Path
    ) -> FilePath:
        return await self._slicer.preview_layer(
            archive, layer=layer, output_file_path=output_file_path
        )

    async def preview_layers(
        self,
        archive: FilePath,
        *,
        layers: Sequence[int],
        output_directory: Path,
    ) -> list[FilePath]:
        return await self._slicer.preview_layers(
            archive, layers=layers, output_directory=output_directory
        )


DragonfruitSlicerSLA = DragonfruitSlicer

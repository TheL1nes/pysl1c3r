from pathlib import Path

from pydantic import FilePath

from slicer_engine.engines.base import BaseFDMSlicerEngine
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerResult,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from slicer_engine.utils import get_orca_slicer

from .model_info import OrcaSlicerModelInfo
from .model_validator import OrcaSlicerModelValidator
from .project_exporter import OrcaSlicerProjectExporter
from .slicer import OrcaSlicerSlicer

__all__ = ["OrcaSlicer"]


class OrcaSlicer(
    BaseFDMSlicerEngine[
        OrcaSlicerSlicerSettingsType,
        OrcaSlicerSliceSettingsType,
        OrcaSlicerSlicerResult,
        OrcaSlicerModelInfomation,
        OrcaSlicerSliceSettingsType,
    ],
):
    def __init__(
        self, *, slicer_settings: OrcaSlicerSlicerSettingsType | None = None
    ):
        super().__init__(
            slicer_settings=(
                slicer_settings
                or OrcaSlicerBBLSlicerSettings(slicer_path=get_orca_slicer())
            )
        )
        self._model_info = OrcaSlicerModelInfo(
            slicer_settings=self.slicer_settings
        )

        self.__model_validator = OrcaSlicerModelValidator(
            slicer_settings=self.slicer_settings, model_info=self._model_info
        )

        self._orca_slicer_slicer = OrcaSlicerSlicer(
            slicer_settings=self.slicer_settings,
            model_validator=self.__model_validator,
        )
        self._orca_slicer_exporter = OrcaSlicerProjectExporter(
            slicer_settings=self.slicer_settings
        )

    async def info(self, *files: Path) -> list[OrcaSlicerModelInfomation]:
        """
        Get information about the given files.

        Args:
            *files: The files to get information about.

        Returns:
            The information about the files.
        """
        return await self._model_info.info(*files)

    async def slice(
        self, *files: Path, settings: OrcaSlicerSliceSettingsType | None = None
    ) -> OrcaSlicerSlicerResult:
        """
        Slice the given files using PrusaSlicer.

        Args:
            *files: The files to slice.
            settings: The slicing settings.

        Returns:
            The slicing result.
        """
        return await self._orca_slicer_slicer.slice(*files, settings=settings)

    async def export_project(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        """
        Export the given files to a 3MF project file.

        Args:
            *files: The model files to include in the 3MF export.
            output_file_path: The path where the 3MF file will be saved.

        Returns:
            The path to the exported 3MF file.
        """
        return await self._orca_slicer_exporter.export(
            *files, output_file_path=output_file_path
        )

    async def estimate(
        self,
        *files: FilePath,
        settings: OrcaSlicerSliceSettingsType | None = None,
    ) -> PrintEstimate:
        return await self._orca_slicer_slicer.estimate(
            *files, settings=settings
        )

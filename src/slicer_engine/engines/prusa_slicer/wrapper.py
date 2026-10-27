from abc import ABC
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, FilePath
from uvtools.core import UVToolsSettings

from slicer_engine.core.schema import BaseSlicerSettings, BaseSliceSettings
from slicer_engine.engines.base import (
    BaseFDMSlicerEngine,
    BaseProjectExporter,
    BaseSLASlicerEngine,
    BaseSlicerEngine,
    ISlicerEngine,
)
from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceResult,
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSModelInfomation,
    PSSLASliceResult,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.utils import get_prusa_slicer

from .common import PSModelInfo
from .fdm import (
    PSFDMModelValidator,
    PSFDMProjectExporter,
    PSFDMSlicer,
)
from .sla import (
    PSSLAModelValidator,
    PSSLAProjectExporter,
    PSSLASlicer,
)

__all__ = ["PrusaSlicer", "PrusaSlicerFDM", "PrusaSlicerSLA"]

SlicerResultType = TypeVar("SlicerResultType", bound=BaseModel)
SliceSettingsType = TypeVar("SliceSettingsType", bound=BaseSliceSettings)
SlicerSettingsType = TypeVar("SlicerSettingsType", bound=BaseSlicerSettings)


class BasePrusaSlicer(
    BaseSlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        SlicerResultType,
        PSModelInfomation,
        SliceSettingsType,
    ],
    ABC,
):
    _model_info: PSModelInfo
    _ps_slicer: ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        SlicerResultType,
        PSModelInfomation,
        SliceSettingsType,
    ]
    _ps_exporter: BaseProjectExporter[
        SlicerSettingsType,
        CommonModelValidator[PSModelInfomation, SlicerSettingsType],
    ]

    async def info(self, *files: Path) -> list[PSModelInfomation]:
        """
        Get information about the given files.

        Args:
            *files: The files to get information about.

        Returns:
            The information about the files.
        """
        return await self._model_info.info(*files)

    async def slice(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> SlicerResultType:
        """
        Slice the given files using PrusaSlicer.

        Args:
            *files: The files to slice.
            settings: The slicing settings.

        Returns:
            The slicing result.
        """
        return await self._ps_slicer.slice(*files, settings=settings)

    async def estimate(
        self, *files: FilePath, settings: SliceSettingsType | None = None
    ) -> PrintEstimate:
        return await self._ps_slicer.estimate(*files, settings=settings)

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
        return await self._ps_exporter.export(
            *files, output_file_path=output_file_path
        )


class PrusaSlicer(
    BasePrusaSlicer[
        PSFDMSlicerSettings,
        PSFDMSliceSettings,
        PSFDMSliceResult,
    ],
    BaseFDMSlicerEngine[
        PSFDMSlicerSettings,
        PSFDMSliceSettings,
        PSFDMSliceResult,
        PSModelInfomation,
        PSFDMSliceSettings,
    ],
):
    def __init__(self, *, slicer_settings: PSFDMSlicerSettings | None = None):
        super().__init__(
            slicer_settings=(
                slicer_settings
                or PSFDMSlicerSettings(slicer_path=get_prusa_slicer())
            )
        )
        self._model_info = PSModelInfo(slicer_settings=self.slicer_settings)
        self.__model_validator = PSFDMModelValidator(
            slicer_settings=self.slicer_settings,
            model_info=self._model_info,  # type: ignore
        )
        self._ps_slicer = PSFDMSlicer(  # pyright: ignore[reportAttributeAccessIssue]
            slicer_settings=self.slicer_settings,
            model_validator=self.__model_validator,
        )
        self._ps_exporter = PSFDMProjectExporter(  # pyright: ignore[reportAttributeAccessIssue]
            slicer_settings=self.slicer_settings
        )


PrusaSlicerFDM = PrusaSlicer  # Alias for clarity


class PrusaSlicerSLA(
    BasePrusaSlicer[
        PSSLASlicerSettings,
        PSSLASliceSettings,
        PSSLASliceResult,
    ],
    BaseSLASlicerEngine[
        PSSLASlicerSettings,
        PSSLASliceSettings,
        PSSLASliceResult,
        PSModelInfomation,
        PSSLASliceSettings,
    ],
):
    def __init__(
        self,
        *,
        slicer_settings: PSSLASlicerSettings | None = None,
        uvtools_settings: UVToolsSettings | None = None,
    ):
        super().__init__(
            slicer_settings=(
                slicer_settings
                or PSSLASlicerSettings(slicer_path=get_prusa_slicer())
            )
        )
        self._model_info = PSModelInfo(slicer_settings=self.slicer_settings)
        self.__model_validator = PSSLAModelValidator(
            slicer_settings=self.slicer_settings,
            model_info=self._model_info,  # pyright: ignore[reportArgumentType]
        )
        self._ps_slicer = PSSLASlicer(  # pyright: ignore[reportAttributeAccessIssue]
            slicer_settings=self.slicer_settings,
            model_validator=self.__model_validator,
            uvtools_settings=uvtools_settings,
        )
        self._ps_exporter = PSSLAProjectExporter(  # pyright: ignore[reportAttributeAccessIssue]
            slicer_settings=self.slicer_settings
        )

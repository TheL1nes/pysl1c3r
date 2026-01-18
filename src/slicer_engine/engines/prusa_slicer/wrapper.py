from abc import ABC
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel
from uvtools.core import UVToolsSettings

from slicer_engine.core.schema import BaseSlicerSettings, BaseSliceSettings
from slicer_engine.engines.base import (
    BaseFDMSlicerEngine,
    BaseSLASlicerEngine,
    BaseSlicerEngine,
    ISlicerEngine,
)
from slicer_engine.engines.prusa_slicer.fdm.slicer import PSFDMSlicer
from slicer_engine.engines.prusa_slicer.model_info import PSModelInfo
from slicer_engine.engines.prusa_slicer.model_validator import (
    PSFDMModelValidator,
    PSSLAModelValidator,
)
from slicer_engine.engines.prusa_slicer.sla.slicer import PSSLASlicer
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

__all__ = ["PrusaSlicer", "PrusaSlicerSLA"]

SlicerResultType = TypeVar("SlicerResultType", bound=BaseModel)
SliceSettingsType = TypeVar("SliceSettingsType", bound=BaseSliceSettings)
SlicerSettingsType = TypeVar("SlicerSettingsType", bound=BaseSlicerSettings)


class BasePrusaSlicer(
    BaseSlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        SlicerResultType,
        PSModelInfomation,
    ],
    ABC,
):
    _model_info: PSModelInfo
    _ps_slicer: ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        SlicerResultType,
        PSModelInfomation,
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

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel, FilePath

from slicer_engine.core import BaseSlicerSettings, BaseSliceSettings

from .engine_settings import BaseEngineSettings

__all__ = [
    "BaseFDMSlicerEngine",
    "BaseSLASlicerEngine",
    "BaseSlicerEngine",
    "ISlicerEngine",
]

SlicerSettingsType = TypeVar("SlicerSettingsType", bound=BaseSlicerSettings)
SliceSettingsType = TypeVar("SliceSettingsType", bound=BaseSliceSettings)
BaseSliceResultType = TypeVar("BaseSliceResultType", bound=BaseModel)
BaseModelInfoResultType = TypeVar("BaseModelInfoResultType", bound=BaseModel)


class ISlicerEngine(
    BaseEngineSettings[SlicerSettingsType],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    ABC,
):
    @abstractmethod
    async def slice(
        self, *files: FilePath, settings: SliceSettingsType | None = None
    ) -> BaseSliceResultType:
        raise NotImplementedError()

    @abstractmethod
    async def info(self, *files: FilePath) -> list[BaseModelInfoResultType]:
        raise NotImplementedError()


class BaseSlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    ABC,
): ...


class BaseSLASlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    ABC,
):
    @abstractmethod
    async def export_sla(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        raise NotImplementedError()


class BaseFDMSlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
    ],
    ABC,
):
    @abstractmethod
    async def export_3mf(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        raise NotImplementedError()

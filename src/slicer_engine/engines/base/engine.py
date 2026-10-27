from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel, FilePath
from typing_extensions import TypeVar as DefaultTypeVar

from slicer_engine.core import BaseSlicerSettings, BaseSliceSettings
from slicer_engine.schemas.engines.estimate import PrintEstimate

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
EstimateSettingsType = DefaultTypeVar(
    "EstimateSettingsType", bound=BaseModel, default=BaseModel
)
EstimateResultType = DefaultTypeVar(
    "EstimateResultType", bound=BaseModel, default=PrintEstimate
)


class ISlicerEngine(
    BaseEngineSettings[SlicerSettingsType],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    ABC,
):
    @abstractmethod
    async def slice(
        self, *files: FilePath, settings: SliceSettingsType | None = None
    ) -> BaseSliceResultType:
        raise NotImplementedError()

    @abstractmethod
    async def estimate(
        self, *files: FilePath, settings: EstimateSettingsType | None = None
    ) -> EstimateResultType:
        raise NotImplementedError()

    @abstractmethod
    async def info(self, *files: FilePath) -> list[BaseModelInfoResultType]:
        raise NotImplementedError()

    @abstractmethod
    async def export_project(
        self, *files: FilePath, output_file_path: Path
    ) -> FilePath:
        raise NotImplementedError()


class BaseSlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    ABC,
): ...


class BaseSLASlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    ABC,
): ...


class BaseFDMSlicerEngine(
    ISlicerEngine[
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    Generic[  # noqa: UP046
        SlicerSettingsType,
        SliceSettingsType,
        BaseSliceResultType,
        BaseModelInfoResultType,
        EstimateSettingsType,
        EstimateResultType,
    ],
    ABC,
): ...

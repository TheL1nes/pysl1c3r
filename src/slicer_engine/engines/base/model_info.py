from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel

from slicer_engine.core import BaseSlicerSettings

from .engine_settings import BaseEngineSettings

__all__ = ["BaseModelInfo", "IModelInfo"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)
ResultType = TypeVar("ResultType", bound=BaseModel)


class IModelInfo(Generic[ResultType], ABC):  # noqa: UP046
    @abstractmethod
    async def info(self, *files: Path) -> list[ResultType]:
        raise NotImplementedError


class BaseModelInfo(
    Generic[SlicerSettings, ResultType],  # noqa: UP046
    BaseEngineSettings[SlicerSettings],
    IModelInfo[ResultType],
    ABC,
):
    @abstractmethod
    async def info(self, *files: Path) -> list[ResultType]:
        raise NotImplementedError

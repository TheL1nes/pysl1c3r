from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from pydantic import BaseModel

from slicer_engine.core import BaseSlicerSettings

__all__ = ["BaseSlicer", "ISlicer"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)
SliceSettings = TypeVar("SliceSettings", bound=BaseModel)
ResultType = TypeVar("ResultType", bound=BaseModel)


class ISlicer(Generic[SlicerSettings, SliceSettings, ResultType], ABC):  # noqa: UP046
    def __init__(self, *, slicer_settings: SlicerSettings):
        self._slicer_settings = slicer_settings

    @property
    def slicer_settings(self):
        return self._slicer_settings

    @abstractmethod
    async def slice(self, *, settings: SliceSettings) -> ResultType:
        raise NotImplementedError


class BaseSlicer(
    Generic[SlicerSettings, SliceSettings, ResultType],  # noqa: UP046
    ISlicer[SlicerSettings, SliceSettings, ResultType],
    ABC,
):
    @abstractmethod
    async def slice(self, *, settings: SliceSettings) -> ResultType:
        raise NotImplementedError

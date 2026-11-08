from abc import ABC
from typing import Generic, TypeVar

from slicer_engine.core import BaseSlicerSettings

__all__ = ["BaseEngineSettings", "IEngineSettings"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)


class IEngineSettings(Generic[SlicerSettings], ABC):  # noqa: UP046
    def __init__(self, *, slicer_settings: SlicerSettings):
        self._slicer_settings = slicer_settings

    @property
    def slicer_settings(self) -> SlicerSettings:
        return self._slicer_settings


class BaseEngineSettings(
    Generic[SlicerSettings],  # noqa: UP046
    IEngineSettings[SlicerSettings],
):
    pass

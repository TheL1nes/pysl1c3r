from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel

from slicer_engine.core import BaseSlicerSettings
from slicer_engine.engines.base.model_validator import IModelValidator

__all__ = ["BaseSlicer", "ISlicer"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)
ModelValidator = TypeVar("ModelValidator", bound=IModelValidator)
SliceSettings = TypeVar("SliceSettings", bound=BaseModel)
ResultType = TypeVar("ResultType", bound=BaseModel)


class ISlicer(
    Generic[SlicerSettings, SliceSettings, ResultType, ModelValidator],  # noqa: UP046
    ABC,
):
    @abstractmethod
    async def slice(
        self, *files: Path, settings: SliceSettings | None = None
    ) -> ResultType: ...


class BaseSlicer(
    Generic[SlicerSettings, SliceSettings, ResultType, ModelValidator],  # noqa: UP046
    ISlicer[SlicerSettings, SliceSettings, ResultType, ModelValidator],
    ABC,
):
    def __init__(
        self,
        *,
        slicer_settings: SlicerSettings,
        model_validator: ModelValidator,
    ):
        self._slicer_settings = slicer_settings
        self._model_validator = model_validator

    @property
    def slicer_settings(self):
        return self._slicer_settings

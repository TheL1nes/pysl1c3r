from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar, final

from pydantic import BaseModel

from slicer_engine.core import BaseSlicerSettings

from .engine_settings import BaseEngineSettings
from .model_validator import IModelValidator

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
    BaseEngineSettings[SlicerSettings],
    ABC,
):
    def __init__(
        self,
        *,
        slicer_settings: SlicerSettings,
        model_validator: ModelValidator,
    ):
        super().__init__(slicer_settings=slicer_settings)
        self._model_validator = model_validator

    async def _before_slice(
        self, *files: Path, settings: SliceSettings | None = None
    ) -> tuple[tuple[Path, ...], SliceSettings | None]:
        await self._model_validator.validate(*files)
        return files, settings

    @final
    async def slice(
        self, *files: Path, settings: SliceSettings | None = None
    ) -> ResultType:
        files, settings = await self._before_slice(*files, settings=settings)
        result = await self._slice(*files, settings=settings)
        return result

    @abstractmethod
    async def _slice(
        self, *files: Path, settings: SliceSettings | None = None
    ) -> ResultType: ...

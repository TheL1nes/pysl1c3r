from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from slicer_engine.core import BaseSlicerSettings

from .engine_settings import BaseEngineSettings
from .model_info import IModelInfo

__all__ = ["BaseModelValidator", "IModelValidator"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)
ModelInfo = TypeVar("ModelInfo", bound=IModelInfo)


class IModelValidator(Generic[ModelInfo], ABC):  # noqa: UP046
    @abstractmethod
    def validate(self, *files: Path) -> None:
        raise NotImplementedError


class BaseModelValidator(
    Generic[ModelInfo, SlicerSettings],  # noqa: UP046
    BaseEngineSettings[SlicerSettings],
    IModelValidator[ModelInfo],
    ABC,
):
    @property
    def model_info(self) -> ModelInfo:
        return self._model_info

    def __init__(
        self, *, slicer_settings: SlicerSettings, model_info: ModelInfo
    ):
        super().__init__(slicer_settings=slicer_settings)
        self._model_info = model_info

    @abstractmethod
    def validate(self, *files: Path) -> None:
        raise NotImplementedError

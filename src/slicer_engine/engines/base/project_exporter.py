from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic.types import FilePath

from slicer_engine.core import BaseSlicerSettings

from .engine_settings import BaseEngineSettings
from .model_validator import IModelValidator

__all__ = ["BaseProjectExporter", "IProjectExporter"]

SlicerSettings = TypeVar("SlicerSettings", bound=BaseSlicerSettings)
ModelValidator = TypeVar("ModelValidator", bound=IModelValidator)


class IProjectExporter(Generic[ModelValidator], ABC):  # noqa: UP046
    @abstractmethod
    async def export(self, *files: Path, output_file_path: Path) -> FilePath:
        raise NotImplementedError


class BaseProjectExporter(
    Generic[SlicerSettings, ModelValidator],  # noqa: UP046
    BaseEngineSettings[SlicerSettings],
    IProjectExporter[ModelValidator],
    ABC,
):
    @abstractmethod
    async def export(self, *files: Path, output_file_path: Path) -> FilePath:
        raise NotImplementedError

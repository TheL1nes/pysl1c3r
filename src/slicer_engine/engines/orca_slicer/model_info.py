from pathlib import Path

from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerSettingsType,
)

from . import orca

__all__ = ["OrcaSlicerModelInfo"]


class OrcaSlicerModelInfo(
    BaseModelInfo[OrcaSlicerSlicerSettingsType, OrcaSlicerModelInfomation]
):
    def info(self, *files: Path) -> list[OrcaSlicerModelInfomation]:
        results: list[OrcaSlicerModelInfomation] = []
        for file in files:
            info = NativeModelInfo.model_validate(
                orca.info(str(file.resolve())), from_attributes=True
            )
            results.append(
                OrcaSlicerModelInfomation(
                    filename=file.name,
                    file_path=file.resolve(),
                    size_x=info.max_x - info.min_x,
                    size_y=info.max_y - info.min_y,
                    size_z=info.max_z - info.min_z,
                    **info.model_dump(),
                )
            )
        return results

from pydantic import Field, FilePath

from slicer_engine.core import BaseModelInfomation, BaseSlicerResult
from slicer_engine.schemas.engines.model_info import ModelInfo

__all__ = [
    "OrcaPreparedMesh",
    "OrcaSlicerModelInfomation",
    "OrcaSlicerPlateModelInformation",
    "TransformMatrix",
]

TransformRow = tuple[float, float, float, float]
TransformMatrix = tuple[TransformRow, TransformRow, TransformRow, TransformRow]


class OrcaPreparedMesh(BaseSlicerResult):
    output_path: FilePath
    geometry: ModelInfo
    transform: TransformMatrix


class OrcaSlicerModelInfomation(BaseModelInfomation):
    size_x: float = Field(ge=0)
    size_y: float = Field(ge=0)
    size_z: float = Field(ge=0)
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    number_of_facets: int = Field(ge=0)
    manifold: bool
    open_edges: int | None = Field(default=None, ge=0)
    number_of_parts: int
    warnings: str | None = None


class OrcaSlicerPlateModelInformation(OrcaSlicerModelInfomation):
    plate_id: int = Field(ge=1)

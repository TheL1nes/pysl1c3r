from pydantic import Field

from slicer_engine.core import BaseModelInfomation

__all__ = ["OrcaSlicerModelInfomation", "OrcaSlicerPlateModelInformation"]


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

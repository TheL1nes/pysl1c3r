from pydantic import BaseModel

__all__ = ["ModelInfo"]


class ModelInfo(BaseModel):
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    volume: float
    number_of_facets: int
    number_of_parts: int
    manifold: bool

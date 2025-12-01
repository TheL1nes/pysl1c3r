from pydantic import BaseModel, Field, FilePath

__all__ = ["PSModelInfomation"]


class PSModelInfomation(BaseModel):
    filename: str
    file_path: FilePath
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
    facets_reversed: int | None = None
    backwards_edges: int | None = None
    number_of_parts: int
    volume: float = Field(ge=0)
    warnings: str | None = None

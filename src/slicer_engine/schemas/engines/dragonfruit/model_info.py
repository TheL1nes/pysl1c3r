from pydantic import AliasPath, ConfigDict, Field

from slicer_engine.core import BaseModelInfomation

__all__ = ["DragonfruitModelInformation"]


class DragonfruitModelInformation(BaseModelInfomation):
    model_config = ConfigDict(populate_by_name=True, allow_inf_nan=False)

    volume: float = Field(ge=0, validation_alias="volume_mm3")
    number_of_facets: int = Field(ge=0, validation_alias="triangles")
    size_x: float = Field(ge=0, validation_alias=AliasPath("bbox", "size", 0))
    size_y: float = Field(ge=0, validation_alias=AliasPath("bbox", "size", 1))
    size_z: float = Field(ge=0, validation_alias=AliasPath("bbox", "size", 2))
    min_x: float = Field(validation_alias=AliasPath("bbox", "min", 0))
    min_y: float = Field(validation_alias=AliasPath("bbox", "min", 1))
    min_z: float = Field(validation_alias=AliasPath("bbox", "min", 2))
    max_x: float = Field(validation_alias=AliasPath("bbox", "max", 0))
    max_y: float = Field(validation_alias=AliasPath("bbox", "max", 1))
    max_z: float = Field(validation_alias=AliasPath("bbox", "max", 2))

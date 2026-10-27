from datetime import timedelta

from pydantic import AliasChoices, ConfigDict, Field, FilePath, JsonValue

from slicer_engine.core import BaseSlicerResult

__all__ = ["DragonfruitSliceResult"]


class DragonfruitSliceResult(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    output_file: FilePath = Field(
        validation_alias=AliasChoices("output_file", "output")
    )
    slice_time: timedelta = Field(
        validation_alias=AliasChoices("slice_time", "total_s")
    )
    layers: int = Field(ge=0)
    layers_per_second: float = Field(ge=0)
    perf: dict[str, JsonValue] = Field(default_factory=dict)

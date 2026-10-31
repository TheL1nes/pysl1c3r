import json
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import ConfigDict, Field, FilePath, JsonValue, model_validator

from slicer_engine.core import (
    BaseSlicerSettings,
    BaseSliceSettings,
)
from slicer_engine.core.schema.mixin import BaseSlicerSchema

from .estimate import DragonfruitEstimateSettings

__all__ = ["DragonfruitSliceSettings", "DragonfruitSlicerSettings"]


class DragonfruitSlicerSettings(BaseSlicerSettings):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    estimate_settings: DragonfruitEstimateSettings = Field(
        default_factory=DragonfruitEstimateSettings
    )

    @property
    def runtime_args(self) -> tuple[str, ...]:
        if self.slicer_path.suffix.lower() == ".appimage":
            return ("--appimage-extract-and-run",)
        return ()


class DragonfruitSliceSettings(BaseSliceSettings, BaseSlicerSchema):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    params_priority_: int = Field(default=1, exclude=True)
    output: Path | None = None
    job: FilePath | None = None
    layer_height: float | None = Field(default=None, gt=0)
    build_width_mm: float | None = Field(default=None, gt=0)
    build_depth_mm: float | None = Field(default=None, gt=0)
    source_width_px: int | None = Field(default=None, gt=0)
    source_height_px: int | None = Field(default=None, gt=0)
    png_compression: (
        Literal["fastest", "balanced", "smallest", "optimal"] | None
    ) = None
    anti_aliasing: Literal["Off", "2x", "4x", "8x"] | None = None
    mirror_x: bool | None = None
    mirror_y: bool | None = None
    metadata_json: dict[str, JsonValue] | None = None

    @model_validator(mode="after")
    def validate_job_flags(self) -> Self:
        if self.job is not None and any(
            value is not None
            for name, value in self.model_dump().items()
            if name not in {"output", "job"}
        ):
            raise ValueError("job cannot be combined with slicing flags")
        return self

    def _convert_option_value_by_type(
        self, field_name: str, value: Any
    ) -> list[str]:
        if value is False:
            return []
        if field_name == "metadata_json" and value is not None:
            value = json.dumps(value)
        return super()._convert_option_value_by_type(field_name, value)

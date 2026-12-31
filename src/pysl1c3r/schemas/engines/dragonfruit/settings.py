from pathlib import Path
from tempfile import gettempdir
from typing import ClassVar

from pydantic import ConfigDict, DirectoryPath, Field, field_validator

from pysl1c3r.core import BaseSlicerSettings, BaseSliceSettings

from .models import EstimateSettings, SliceJob

__all__ = [
    "DragonfruitSliceSettings",
    "DragonfruitSlicerSettings",
    "MaterialTiming",
]


class DragonfruitSlicerSettings(EstimateSettings, BaseSlicerSettings): ...


class DragonfruitSliceSettings(BaseSliceSettings):
    output: DirectoryPath = Field(default_factory=lambda: Path(gettempdir()))
    estimate: EstimateSettings | None = None
    job: SliceJob = Field(default_factory=SliceJob)

    @field_validator("output", mode="before")
    @classmethod
    def normalize_output(cls, value: str | Path) -> str:
        # JSON validation expects a string even when the default factory returns a Path.
        return str(value) if isinstance(value, Path) else value


class MaterialTiming(BaseSliceSettings):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        populate_by_name=True, extra="forbid", strict=True, allow_inf_nan=False
    )

    normal_exposure_s: float = Field(alias="normalExposureSec", gt=0)
    bottom_exposure_s: float = Field(alias="bottomExposureSec", gt=0)
    bottom_layer_count: int = Field(alias="bottomLayerCount", ge=0)
    lift_distance_mm: float = Field(alias="liftDistanceMm", ge=0)
    lift_speed_mm_min: float = Field(alias="liftSpeedMmMin", gt=0)
    retract_speed_mm_min: float = Field(alias="retractSpeedMmMin", gt=0)
    bottom_lift_distance_mm: float = Field(alias="bottomLiftDistanceMm", ge=0)
    bottom_lift_speed_mm_min: float = Field(alias="bottomLiftSpeedMmMin", gt=0)
    bottom_retract_speed_mm_min: float = Field(
        alias="bottomRetractSpeedMmMin", gt=0
    )
    wait_before_cure_s: float = Field(alias="waitTimeBeforeCureSec", ge=0)
    wait_after_cure_s: float = Field(alias="waitTimeAfterCureSec", ge=0)
    bottom_wait_before_cure_s: float = Field(
        alias="bottomWaitTimeBeforeCureSec", ge=0
    )
    bottom_wait_after_cure_s: float = Field(
        alias="bottomWaitTimeAfterCureSec", ge=0
    )

from datetime import timedelta
from math import isclose
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FilePath, model_validator

__all__ = ["DragonfruitEstimate", "DragonfruitEstimateSettings"]


class DragonfruitEstimateSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    material_density_g_ml: float = Field(default=1.1, gt=0)
    exposure_time_s: float = Field(default=2.5, gt=0)
    bottom_exposure_time_s: float = Field(default=28, gt=0)
    bottom_layer_count: int = Field(default=5, ge=0)
    lift_distance_mm: float = Field(default=6, ge=0)
    lift_speed_mm_min: float = Field(default=60, gt=0)
    retract_speed_mm_min: float = Field(default=150, gt=0)
    wait_before_exposure_s: float = Field(default=0, ge=0)
    wait_after_exposure_s: float = Field(default=0, ge=0)
    layer_height_mm: float = Field(default=0.05, gt=0)
    build_width_mm: float = Field(default=218, gt=0)
    build_depth_mm: float = Field(default=122, gt=0)
    auto_supports: bool = True
    object_elevation_mm: float = Field(default=5, ge=0)
    scan_pixel_size_mm: float = Field(default=0.3, gt=0)
    support_spacing_mm: float = Field(default=3, gt=0)
    support_pillar_diameter_mm: float = Field(default=1, gt=0)
    support_tip_diameter_mm: float = Field(default=0.4, gt=0)
    support_head_height_mm: float = Field(default=1, gt=0)
    support_base_diameter_mm: float = Field(default=3, gt=0)
    support_base_height_mm: float = Field(default=0.8, gt=0)
    threads: int = Field(default=2, ge=1, le=32)

    @model_validator(mode="after")
    def validate_support_geometry(self) -> Self:
        if not (
            self.support_tip_diameter_mm
            <= self.support_pillar_diameter_mm
            <= self.support_base_diameter_mm
            <= self.support_spacing_mm
        ):
            raise ValueError(
                "Require tip diameter <= pillar diameter <= base diameter <= spacing"
            )
        if self.auto_supports and self.object_elevation_mm <= 0:
            raise ValueError(
                "Automatic supports require a positive object_elevation_mm"
            )
        return self


class DragonfruitEstimate(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    material_g: float = Field(ge=0)
    material_ml: float = Field(ge=0)
    model_material_g: float = Field(ge=0)
    model_material_ml: float = Field(ge=0)
    support_material_g: float = Field(ge=0)
    support_material_ml: float = Field(ge=0)
    estimated_print_time: timedelta = Field(ge=timedelta(0))
    layers: int = Field(gt=0)
    support_count: int = Field(ge=0)
    support_strategy: Literal["columns_v1"]
    calculation_time: timedelta = Field(ge=timedelta(0))
    output_mesh: FilePath | None = None

    @model_validator(mode="after")
    def validate_material_totals(self) -> Self:
        for unit, total, parts in (
            (
                "g",
                self.material_g,
                self.model_material_g + self.support_material_g,
            ),
            (
                "ml",
                self.material_ml,
                self.model_material_ml + self.support_material_ml,
            ),
        ):
            if not isclose(total, parts, rel_tol=1e-6, abs_tol=1e-9):
                raise ValueError(
                    f"material_{unit} must equal model plus supports"
                )
        return self

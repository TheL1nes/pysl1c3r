from math import isclose
from typing import ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FilePath, model_validator

from pysl1c3r.core import (
    BaseModelInfomation,
    BaseSlicerResult,
    BaseSliceSettings,
)
from pysl1c3r.schemas.engines.estimate import PrintEstimate

__all__ = [
    "Estimate",
    "EstimateSettings",
    "ModelInfo",
    "SliceJob",
    "SliceResult",
]


class EstimateSettings(BaseSliceSettings):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", allow_inf_nan=False
    )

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
    build_height_mm: float | None = Field(default=None, gt=0)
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


class Estimate(PrintEstimate):
    model_triangle_count: int = Field(gt=0)
    layers: int = Field(gt=0)
    support_count: int = Field(ge=0)
    support_strategy: Literal["columns_v1"]
    calculation_time: float = Field(
        ge=0, description="Calculation time in seconds."
    )
    output_mesh: FilePath | None = None

    @model_validator(mode="after")
    def validate_material_totals(self) -> Self:
        for unit, total, model, support in (
            (
                "g",
                self.material_g,
                self.model_material_g,
                self.support_material_g,
            ),
            (
                "ml",
                self.material_ml,
                self.model_material_ml,
                self.support_material_ml,
            ),
        ):
            if total is None or model is None or support is None:
                continue
            if not isclose(total, model + support, rel_tol=1e-6, abs_tol=1e-9):
                raise ValueError(
                    f"material_{unit} must equal model plus supports"
                )
        return self


class SliceJob(BaseModel, validate_assignment=True, validate_default=True):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", allow_inf_nan=False
    )
    output_format: str = ".ctb"
    format_version: str | None = None
    source_width_px: int = Field(default=640, gt=0)
    source_height_px: int = Field(default=480, gt=0)
    width_px: int = Field(default=640, gt=0)
    height_px: int = Field(default=480, gt=0)
    x_packing_mode: str = "none"
    build_width_mm: float = Field(default=218, gt=0)
    build_depth_mm: float = Field(default=122, gt=0)
    layer_height_mm: float = Field(default=0.05, gt=0)
    total_layers: int = Field(default=1, gt=0)
    export_thumbnail_png_base64: str | None = None
    png_compression_strategy: str = "balanced"
    container_compression_level: int = Field(default=2, ge=0, le=9)
    anti_aliasing_level: str = "Off"
    anti_aliasing_mode: str = "Blur"
    blur_brush_radius_px: int = Field(default=1, ge=0)
    blur_brush_kernel: str = "gaussian"
    blur_brush_sigma_x: float = 0.5
    blur_brush_sigma_y: float = 0.5
    z_blur_radius_layers: int = Field(default=0, ge=0)
    z_blur_kernel: str = "box"
    z_blur_sigma: float = 0.5
    aa_on_supports: bool = False
    model_triangle_count: int = Field(default=0, ge=0)
    minimum_aa_alpha_percent: float = Field(default=35, ge=0, le=100)
    mirror_x: bool = False
    mirror_y: bool = False
    z_blend_look_back: int = Field(default=2, ge=0)
    z_blend_minimum_alpha_percent: float = Field(default=0, ge=0, le=100)
    z_blend_max_alpha_percent: float = Field(default=90, ge=0, le=100)
    z_blend_custom_lut: list[int] | None = None
    zaa_kernel: str | None = None
    zaa_pattern: str | None = None
    zaa_duplicate_z: bool | None = None
    dither_enabled: bool = False
    dither_bit_depth: int | None = None
    dither_device_gamma: float = 3
    triangles_xyz: list[float] = Field(default_factory=list)
    metadata_json: str = "{}"


class SliceResult(BaseSlicerResult):
    output_path: FilePath
    estimate: Estimate
    settings: SliceJob


class ModelInfo(BaseModelInfomation):
    number_of_parts: int
    manifold: bool
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    number_of_facets: int = Field(ge=0)

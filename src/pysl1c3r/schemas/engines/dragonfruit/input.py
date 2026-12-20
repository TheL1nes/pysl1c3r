# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, ClassVar

from pydantic import AliasChoices, ConfigDict, Field, model_validator

from pysl1c3r.core import BaseSliceSettings


class Settings(BaseSliceSettings):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
    )
    material_density_g_ml: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    exposure_time_s: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    bottom_exposure_time_s: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    bottom_layer_count: Annotated[int, Field(ge=0, le=4294967295)]
    lift_distance_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    lift_speed_mm_min: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    retract_speed_mm_min: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    wait_before_exposure_s: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    wait_after_exposure_s: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    layer_height_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    build_width_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    build_depth_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    build_height_mm: (
        (
            Annotated[
                float,
                Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308),
            ]
        )
        | None
    ) = None
    auto_supports: bool
    object_elevation_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    scan_pixel_size_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_spacing_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_pillar_diameter_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_tip_diameter_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_head_height_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_base_diameter_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    support_base_height_mm: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ]
    threads: Annotated[int, Field(ge=0, le=4294967295)]

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


class SliceJobV3(BaseSliceSettings):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
    )
    output_format: str
    format_version: (str) | None = None
    source_width_px: Annotated[int, Field(ge=0, le=4294967295)]
    source_height_px: Annotated[int, Field(ge=0, le=4294967295)]
    width_px: Annotated[int, Field(ge=0, le=4294967295)]
    height_px: Annotated[int, Field(ge=0, le=4294967295)]
    x_packing_mode: str = "none"
    build_width_mm: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    build_depth_mm: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    layer_height_mm: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ]
    total_layers: Annotated[int, Field(ge=0, le=4294967295)]
    export_thumbnail_png_base64: (str) | None = None
    png_compression_strategy: str = "balanced"
    container_compression_level: Annotated[int, Field(ge=0, le=255)] = 2
    anti_aliasing_level: str = "Off"
    anti_aliasing_mode: str = "Blur"
    blur_brush_radius_px: Annotated[int, Field(ge=0, le=4294967295)] = 1
    blur_brush_kernel: str = "gaussian"
    blur_brush_sigma_x: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ] = Field(
        default=0.5,
        validation_alias=AliasChoices("blur_brush_sigma_x", "blur_brush_sigma"),
    )
    blur_brush_sigma_y: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ] = 0.5
    z_blur_radius_layers: Annotated[int, Field(ge=0, le=4294967295)] = 0
    z_blur_kernel: str = "box"
    z_blur_sigma: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ] = 0.5
    aa_on_supports: bool = False
    model_triangle_count: Annotated[int, Field(ge=0, le=4294967295)] = 0
    minimum_aa_alpha_percent: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ] = 35.0
    mirror_x: bool = False
    mirror_y: bool = False
    z_blend_look_back: Annotated[int, Field(ge=0, le=4294967295)] = 2
    z_blend_minimum_alpha_percent: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ] = 0.0
    z_blend_max_alpha_percent: Annotated[
        float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
    ] = 90.0
    z_blend_custom_lut: (list[Annotated[int, Field(ge=0, le=255)]]) | None = (
        None
    )
    zaa_kernel: (str) | None = None
    zaa_pattern: (str) | None = None
    zaa_duplicate_z: (bool) | None = None
    dither_enabled: bool = False
    dither_bit_depth: (Annotated[int, Field(ge=0, le=4294967295)]) | None = None
    dither_device_gamma: Annotated[
        float, Field(ge=-1.7976931348623157e308, le=1.7976931348623157e308)
    ] = 3.0
    triangles_xyz: list[
        Annotated[
            float, Field(ge=-3.4028234663852886e38, le=3.4028234663852886e38)
        ]
    ]
    metadata_json: str

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init[T](cls, data: T) -> T:
        return data


__all__ = ["Settings", "SliceJobV3"]

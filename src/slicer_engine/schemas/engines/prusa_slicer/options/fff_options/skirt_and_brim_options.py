from typing import Literal

from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["SkirtAndBrimOptions"]


class SkirtAndBrimOptions(BasePrusaSlicerOptions):
    # --brim-separation N
    # Offset of brim from the printed object.
    # The offset is applied after the elephant foot compensation. (mm, default: 0)
    brim_separation: float | None = None

    # --brim-type
    # The places where the brim will be printed around each object on the first layer.
    # Options: no_brim, outer_only, inner_only, outer_and_inner; default: outer_only
    brim_type: (
        Literal["no_brim", "outer_only", "inner_only", "outer_and_inner"] | None
    ) = None

    # --brim-width N
    # The horizontal width of the brim that will be printed around each object on the first layer.
    # When raft is used, no brim is generated (use raft_first_layer_expansion). (mm, default: 0)
    brim_width: float | None = Field(ge=0)

    # --skirt-distance N
    # Distance between skirt and brim or objects. (mm, default: 6)
    skirt_distance: float | None = Field(ge=0)

    # --skirt-height N
    # Height of skirt in layers. (layers, default: 1)
    skirt_height: int | None = Field(ge=0)

    # --skirts N
    # Number of skirt loops. Zero disables skirt. (default: 1)
    skirts: int | None = Field(ge=0)

    # --min-skirt-length
    # Minimum skirt loops to consume filament. Applies to each extruder in multi-extruder setups. (mm, default: 0)
    min_skirt_length: float | None = Field(ge=0)

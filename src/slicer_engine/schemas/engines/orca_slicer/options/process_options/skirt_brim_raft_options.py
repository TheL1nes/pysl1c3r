from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["SkirtBrimRaftOptions"]

BrimType = Literal[
    "no_brim", "outer_only", "inner_only", "outer_and_inner", "auto_brim"
]
SkirtType = Literal["draft_shield"]


class SkirtBrimRaftOptions(BaseOrcaSlicerProcessOptions):
    """Skirt, brim, and raft settings for OrcaSlicer process configuration."""

    # brim_type
    # Type of brim to generate
    brim_type: BrimType | None = Field(
        default=None, description="Type of brim to generate"
    )

    # brim_width (mm)
    # Width of the brim
    brim_width: int | float | None = Field(
        default=None, ge=0, description="Width of the brim in mm"
    )

    # brim_object_gap (mm)
    # Gap between brim and object
    brim_object_gap: float | None = Field(
        default=None, ge=0, description="Gap between brim and object in mm"
    )

    # brim_ears_max_angle (degrees)
    # Maximum angle for brim ears
    brim_ears_max_angle: float | None = Field(
        default=None, ge=0, le=180, description="Maximum angle for brim ears"
    )

    # brim_ears_detection_length (mm)
    # Detection length for brim ears
    brim_ears_detection_length: int | None = Field(
        default=None, ge=0, description="Detection length for brim ears in mm"
    )

    # skirt_distance (mm)
    # Distance of skirt from object
    skirt_distance: float | None = Field(
        default=None, ge=0, description="Distance of skirt from object in mm"
    )

    # skirt_height (layers)
    # Height of skirt in layers
    skirt_height: float | None = Field(
        default=None, ge=0, description="Height of skirt in layers"
    )

    # skirt_loops
    # Number of skirt loops
    skirt_loops: int | None = Field(
        default=None, ge=0, description="Number of skirt loops"
    )

    # min_skirt_length (mm)
    # Minimum length of skirt
    min_skirt_length: float | None = Field(
        default=None, ge=0, description="Minimum length of skirt in mm"
    )

    # skirt_type
    # Type of skirt
    skirt_type: SkirtType | str | None = Field(
        default=None, description="Type of skirt"
    )

    # raft_layers
    # Number of raft layers
    raft_layers: int | None = Field(
        default=None, ge=0, description="Number of raft layers"
    )

    # raft_contact_distance (mm)
    # Distance between raft and object
    raft_contact_distance: float | None = Field(
        default=None, ge=0, description="Distance between raft and object in mm"
    )

    # raft_expansion (mm)
    # Expansion of raft beyond object
    raft_expansion: float | None = Field(
        default=None, ge=0, description="Expansion of raft beyond object in mm"
    )

    # raft_first_layer_density (%)
    # Density of first raft layer as percentage string
    raft_first_layer_density: str | None = Field(
        default=None, description="Density of first raft layer as percentage"
    )

    # raft_first_layer_expansion (mm)
    # Expansion of first raft layer
    raft_first_layer_expansion: float | None = Field(
        default=None, ge=0, description="Expansion of first raft layer in mm"
    )

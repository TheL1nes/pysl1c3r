from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["AdvancedOptions"]

PrintSequence = Literal["by layer", "by object"]
DraftShield = Literal["disabled", "limited", "enabled"]
WallInfillOrder = Literal[
    "inner wall/outer wall/infill",
    "outer wall/inner wall/infill",
    "infill/inner wall/outer wall",
    "infill/outer wall/inner wall",
    "inner-outer-inner wall/infill",
]


class AdvancedOptions(BaseOrcaSlicerProcessOptions):
    """Advanced settings for OrcaSlicer process configuration."""

    # spiral_mode
    # Enable spiral/vase mode
    spiral_mode: bool | None = Field(
        default=None, description="Enable spiral/vase mode"
    )

    # print_sequence
    # Print sequence (by layer or by object)
    print_sequence: PrintSequence | None = Field(
        default=None, description="Print sequence (by layer or by object)"
    )

    # enable_prime_tower
    # Enable prime tower for multi-material
    enable_prime_tower: bool | None = Field(
        default=None, description="Enable prime tower for multi-material"
    )

    # prime_tower_width (mm)
    # Width of prime tower
    prime_tower_width: int | None = Field(
        default=None, ge=0, description="Width of prime tower in mm"
    )

    # prime_volume (mm^3)
    # Volume to prime
    prime_volume: int | None = Field(
        default=None, ge=0, description="Volume to prime in mm^3"
    )

    # precise_outer_wall
    # Use precise positioning for outer walls
    precise_outer_wall: bool | None = Field(
        default=None, description="Use precise positioning for outer walls"
    )

    # reduce_crossing_wall
    # Reduce wall crossing during travel
    reduce_crossing_wall: bool | None = Field(
        default=None, description="Reduce wall crossing during travel"
    )

    # adaptive_layer_height
    # Enable adaptive layer height
    adaptive_layer_height: bool | None = Field(
        default=None, description="Enable adaptive layer height"
    )

    # elefant_foot_compensation (mm)
    # Compensation for elephant foot
    elefant_foot_compensation: float | None = Field(
        default=None, ge=0, description="Compensation for elephant foot in mm"
    )

    # xy_hole_compensation (mm)
    # XY compensation for holes
    xy_hole_compensation: float | None = Field(
        default=None, description="XY compensation for holes in mm"
    )

    # xy_contour_compensation (mm)
    # XY compensation for contours
    xy_contour_compensation: float | None = Field(
        default=None, description="XY compensation for contours in mm"
    )

    # bridge_flow
    # Flow ratio for bridges
    bridge_flow: float | None = Field(
        default=None, gt=0, description="Flow ratio for bridges"
    )

    # bridge_no_support
    # Maximum bridge length without support
    bridge_no_support: bool | None = Field(
        default=None, description="Bridge without support"
    )

    # max_bridge_length (mm)
    # Maximum bridge length
    max_bridge_length: int | None = Field(
        default=None, ge=0, description="Maximum bridge length in mm"
    )

    # thick_bridges
    # Enable thick bridges
    thick_bridges: bool | None = Field(
        default=None, description="Enable thick bridges"
    )

    # filename_format
    # Format for output filename
    filename_format: str | None = Field(
        default=None, description="Format for output filename"
    )

    # gcode_comments
    # Add comments to G-code
    gcode_comments: bool | None = Field(
        default=None, description="Add comments to G-code"
    )

    # gcode_label_objects
    # Label objects in G-code
    gcode_label_objects: bool | None = Field(
        default=None, description="Label objects in G-code"
    )

    # exclude_object
    # Enable exclude object feature
    exclude_object: bool | None = Field(
        default=None, description="Enable exclude object feature"
    )

    # slow_down_for_layer_cooling
    # Slow down for layer cooling
    slow_down_for_layer_cooling: bool | None = Field(
        default=None, description="Slow down for layer cooling"
    )

    # slow_down_layer_time (seconds)
    # Target layer time for slowdown
    slow_down_layer_time: int | None = Field(
        default=None,
        ge=0,
        description="Target layer time for slowdown in seconds",
    )

    # slow_down_min_speed (mm/s)
    # Minimum speed during slowdown
    slow_down_min_speed: float | None = Field(
        default=None, ge=0, description="Minimum speed during slowdown in mm/s"
    )

    # draft_shield
    # Enable draft shield around prints
    draft_shield: DraftShield | None = Field(
        default=None, description="Draft shield mode"
    )

    # enable_arc_fitting
    # Enable arc fitting for G-code
    enable_arc_fitting: bool | None = Field(
        default=None, description="Enable arc fitting for G-code"
    )

    # interface_shells
    # Force solid shells between adjacent materials/volumes
    interface_shells: bool | None = Field(
        default=None,
        description="Force solid shells between adjacent materials",
    )

    # wipe_tower_no_sparse_layers
    # Do not print sparse layers on wipe tower
    wipe_tower_no_sparse_layers: bool | None = Field(
        default=None, description="No sparse layers on wipe tower"
    )

    # reduce_infill_retraction
    # Reduce retractions on infill moves
    reduce_infill_retraction: bool | None = Field(
        default=None, description="Reduce retractions on infill moves"
    )

    # standby_temperature_delta (degrees)
    # Temperature delta for standby extruder
    standby_temperature_delta: int | None = Field(
        default=None, description="Temperature delta for standby extruder"
    )

    # scarf_angle_threshold (degrees)
    # Angle threshold for scarf joint seam
    scarf_angle_threshold: int | None = Field(
        default=None, ge=0, description="Angle threshold for scarf joint seam"
    )

    # smooth_coefficient
    # Smoothing coefficient for adaptive layer height
    smooth_coefficient: float | None = Field(
        default=None,
        ge=0,
        description="Smoothing coefficient for adaptive layer height",
    )

    # max_travel_detour_distance (mm)
    # Maximum travel detour distance to avoid crossing walls
    max_travel_detour_distance: float | None = Field(
        default=None, ge=0, description="Maximum travel detour distance in mm"
    )

    # internal_bridge_support_thickness (mm)
    # Thickness of internal bridge support
    internal_bridge_support_thickness: float | None = Field(
        default=None,
        ge=0,
        description="Internal bridge support thickness in mm",
    )

    # wall_infill_order
    # Order of wall and infill printing
    wall_infill_order: WallInfillOrder | None = Field(
        default=None, description="Order of wall and infill printing"
    )

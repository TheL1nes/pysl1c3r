from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["SpeedOptions"]


class SpeedOptions(BaseOrcaSlicerProcessOptions):
    """Speed settings for OrcaSlicer process configuration."""

    # outer_wall_speed (mm/s)
    # Speed for printing outer walls/perimeters
    outer_wall_speed: int | None = Field(
        default=None, ge=1, description="Speed for outer walls in mm/s"
    )

    # inner_wall_speed (mm/s)
    # Speed for printing inner walls/perimeters
    inner_wall_speed: int | None = Field(
        default=None, ge=1, description="Speed for inner walls in mm/s"
    )

    # sparse_infill_speed (mm/s)
    # Speed for printing sparse infill
    sparse_infill_speed: float | None = Field(
        default=None, ge=1, description="Speed for sparse infill in mm/s"
    )

    # internal_solid_infill_speed (mm/s)
    # Speed for printing internal solid infill
    internal_solid_infill_speed: int | None = Field(
        default=None,
        ge=1,
        description="Speed for internal solid infill in mm/s",
    )

    # top_surface_speed (mm/s)
    # Speed for printing top surfaces
    top_surface_speed: int | None = Field(
        default=None, ge=1, description="Speed for top surface in mm/s"
    )

    # travel_speed (mm/s)
    # Speed for non-printing travel moves
    travel_speed: int | None = Field(
        default=None, ge=1, description="Travel speed in mm/s"
    )

    # bridge_speed (mm/s)
    # Speed for printing bridges
    bridge_speed: float | None = Field(
        default=None, ge=1, description="Speed for bridges in mm/s"
    )

    # gap_infill_speed (mm/s)
    # Speed for printing gap fill
    gap_infill_speed: float | None = Field(
        default=None, ge=1, description="Speed for gap fill in mm/s"
    )

    # initial_layer_speed (mm/s)
    # Speed for printing the first layer
    initial_layer_speed: int | None = Field(
        default=None, ge=1, description="Speed for first layer in mm/s"
    )

    # initial_layer_infill_speed (mm/s)
    # Speed for printing infill on the first layer
    initial_layer_infill_speed: int | None = Field(
        default=None, ge=1, description="Speed for first layer infill in mm/s"
    )

    # support_speed (mm/s)
    # Speed for printing support material
    support_speed: float | None = Field(
        default=None, ge=1, description="Speed for support material in mm/s"
    )

    # support_interface_speed (mm/s)
    # Speed for printing support interface layers
    support_interface_speed: float | None = Field(
        default=None, ge=1, description="Speed for support interface in mm/s"
    )

    # overhang_1_4_speed (mm/s)
    # Speed for 25% overhang
    overhang_1_4_speed: int | None = Field(
        default=None, ge=0, description="Speed for 25% overhang in mm/s"
    )

    # overhang_2_4_speed (mm/s)
    # Speed for 50% overhang
    overhang_2_4_speed: int | None = Field(
        default=None, ge=0, description="Speed for 50% overhang in mm/s"
    )

    # overhang_3_4_speed (mm/s)
    # Speed for 75% overhang
    overhang_3_4_speed: int | None = Field(
        default=None, ge=0, description="Speed for 75% overhang in mm/s"
    )

    # overhang_4_4_speed (mm/s)
    # Speed for 100% overhang
    overhang_4_4_speed: int | None = Field(
        default=None, ge=0, description="Speed for 100% overhang in mm/s"
    )

    # small_perimeter_speed (% or mm/s)
    # Speed for small perimeters as percentage
    small_perimeter_speed: str | None = Field(
        default=None, description="Speed for small perimeters (% or mm/s)"
    )

    # overhang_totally_speed (mm/s)
    # Speed for total overhang (fully unsupported)
    overhang_totally_speed: int | None = Field(
        default=None, ge=0, description="Speed for total overhang in mm/s"
    )

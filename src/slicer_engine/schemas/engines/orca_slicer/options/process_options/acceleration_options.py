from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["AccelerationOptions"]


class AccelerationOptions(BaseOrcaSlicerProcessOptions):
    """Acceleration settings for OrcaSlicer process configuration."""

    # default_acceleration (mm/s^2)
    # Default acceleration for all moves
    default_acceleration: int | None = Field(
        default=None, ge=0, description="Default acceleration in mm/s^2"
    )

    # outer_wall_acceleration (mm/s^2 or %)
    # Acceleration for outer walls
    outer_wall_acceleration: int | str | None = Field(
        default=None, description="Outer wall acceleration (mm/s^2 or %)"
    )

    # inner_wall_acceleration (mm/s^2 or %)
    # Acceleration for inner walls
    inner_wall_acceleration: int | str | None = Field(
        default=None, description="Inner wall acceleration (mm/s^2 or %)"
    )

    # travel_acceleration (mm/s^2)
    # Acceleration for travel moves
    travel_acceleration: int | None = Field(
        default=None, ge=0, description="Travel acceleration in mm/s^2"
    )

    # bridge_acceleration (% or mm/s^2)
    # Acceleration for bridges
    bridge_acceleration: str | int | None = Field(
        default=None, description="Bridge acceleration (% or mm/s^2)"
    )

    # sparse_infill_acceleration (% or mm/s^2)
    # Acceleration for sparse infill
    sparse_infill_acceleration: str | int | None = Field(
        default=None, description="Sparse infill acceleration (% or mm/s^2)"
    )

    # internal_solid_infill_acceleration (% or mm/s^2)
    # Acceleration for internal solid infill
    internal_solid_infill_acceleration: str | int | None = Field(
        default=None,
        description="Internal solid infill acceleration (% or mm/s^2)",
    )

    # initial_layer_acceleration (mm/s^2)
    # Acceleration for the first layer
    initial_layer_acceleration: int | None = Field(
        default=None, ge=0, description="First layer acceleration in mm/s^2"
    )

    # top_surface_acceleration (mm/s^2)
    # Acceleration for top surfaces
    top_surface_acceleration: int | None = Field(
        default=None, ge=0, description="Top surface acceleration in mm/s^2"
    )

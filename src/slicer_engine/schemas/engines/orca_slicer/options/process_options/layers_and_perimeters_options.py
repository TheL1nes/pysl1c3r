from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["LayersAndPerimetersOptions"]

SeamPosition = Literal["nearest", "aligned", "back", "random"]
WallGenerator = Literal["arachne", "classic"]
WallSequence = Literal[
    "inner wall/outer wall", "outer wall/inner wall", "inner/outer/inner"
]


class LayersAndPerimetersOptions(BaseOrcaSlicerProcessOptions):
    """Layer and perimeter settings for OrcaSlicer process configuration."""

    # layer_height (mm)
    # Height of each layer
    layer_height: float | None = Field(
        default=None, gt=0, le=1.0, description="Layer height in mm"
    )

    # initial_layer_print_height (mm)
    # Height of the first layer
    initial_layer_print_height: float | None = Field(
        default=None, gt=0, description="First layer height in mm"
    )

    # wall_loops
    # Number of perimeter loops/walls
    wall_loops: int | None = Field(
        default=None, ge=1, description="Number of perimeter loops"
    )

    # top_shell_layers
    # Number of solid layers on top
    top_shell_layers: int | None = Field(
        default=None, ge=0, description="Number of top solid layers"
    )

    # bottom_shell_layers
    # Number of solid layers on bottom
    bottom_shell_layers: int | None = Field(
        default=None, ge=0, description="Number of bottom solid layers"
    )

    # top_shell_thickness (mm)
    # Thickness of top shell
    top_shell_thickness: int | None = Field(
        default=None, ge=0, description="Thickness of top shell in mm"
    )

    # bottom_shell_thickness (mm)
    # Thickness of bottom shell
    bottom_shell_thickness: int | None = Field(
        default=None, ge=0, description="Thickness of bottom shell in mm"
    )

    # seam_position
    # Position of the seam on perimeters
    seam_position: SeamPosition | None = Field(
        default=None, description="Position of seam on perimeters"
    )

    # detect_thin_wall
    # Enable thin wall detection
    detect_thin_wall: bool | None = Field(
        default=None, description="Enable thin wall detection"
    )

    # detect_overhang_wall
    # Enable overhang detection for walls
    detect_overhang_wall: bool | None = Field(
        default=None, description="Enable overhang detection"
    )

    # spiral_mode
    # Enable spiral/vase mode
    spiral_mode: bool | None = Field(
        default=None, description="Enable spiral/vase mode"
    )

    # only_one_wall_top
    # Use only one wall for top surfaces
    only_one_wall_top: bool | None = Field(
        default=None, description="Use only one wall for top surfaces"
    )

    # only_one_wall_first_layer
    # Use only one wall for first layer
    only_one_wall_first_layer: bool | None = Field(
        default=None, description="Use only one wall for first layer"
    )

    # wall_generator
    # Wall generation algorithm
    wall_generator: WallGenerator | None = Field(
        default=None, description="Wall generation algorithm"
    )

    # wall_sequence
    # Order of wall printing
    wall_sequence: WallSequence | None = Field(
        default=None, description="Order of wall printing"
    )

    # extra_perimeters_on_overhangs
    # Add extra perimeters on overhangs
    extra_perimeters_on_overhangs: int | None = Field(
        default=None, ge=0, description="Extra perimeters on overhangs"
    )

    # precise_outer_wall
    # Use precise positioning for outer walls
    precise_outer_wall: bool | None = Field(
        default=None, description="Use precise positioning for outer walls"
    )

    # alternate_extra_wall
    # Alternate extra wall
    alternate_extra_wall: int | None = Field(
        default=None, ge=0, description="Alternate extra wall"
    )

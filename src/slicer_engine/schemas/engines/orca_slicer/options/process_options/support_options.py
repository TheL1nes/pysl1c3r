from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["SupportOptions"]

SupportType = Literal[
    "normal(auto)", "tree(auto)", "normal(manual)", "tree(manual)"
]
SupportStyle = Literal[
    "default",
    "grid",
    "snug",
    "tree_slim",
    "tree_strong",
    "tree_hybrid",
    "organic",
]
SupportBasePattern = Literal[
    "default",
    "rectilinear",
    "rectilinear-grid",
    "honeycomb",
    "lightning",
    "hollow",
]
SupportInterfacePattern = Literal[
    "auto", "rectilinear", "concentric", "rectilinear_interlaced", "grid"
]


class SupportOptions(BaseOrcaSlicerProcessOptions):
    """Support material settings for OrcaSlicer process configuration."""

    # enable_support
    # Enable support material generation
    enable_support: bool | None = Field(
        default=None, description="Enable support material generation"
    )

    # support_type
    # Type of support generation
    support_type: SupportType | None = Field(
        default=None, description="Type of support generation"
    )

    # support_style
    # Style of support structure
    support_style: SupportStyle | None = Field(
        default=None, description="Style of support structure"
    )

    # support_threshold_angle (degrees)
    # Overhang angle threshold for support
    support_threshold_angle: float | None = Field(
        default=None,
        ge=0,
        le=90,
        description="Overhang angle threshold for support",
    )

    # support_on_build_plate_only
    # Only generate support from build plate
    support_on_build_plate_only: bool | None = Field(
        default=None, description="Only generate support from build plate"
    )

    # support_line_width (mm)
    # Line width for support
    support_line_width: float | None = Field(
        default=None, gt=0, description="Line width for support in mm"
    )

    # support_speed (mm/s)
    # Speed for support material
    support_speed: float | None = Field(
        default=None, ge=1, description="Speed for support material in mm/s"
    )

    # support_top_z_distance (mm)
    # Gap between support and object top
    support_top_z_distance: float | None = Field(
        default=None, ge=0, description="Gap between support and object top"
    )

    # support_bottom_z_distance (mm)
    # Gap between support and object bottom
    support_bottom_z_distance: float | None = Field(
        default=None, ge=0, description="Gap between support and object bottom"
    )

    # support_interface_top_layers
    # Number of support interface layers on top
    support_interface_top_layers: int | None = Field(
        default=None,
        ge=0,
        description="Number of support interface layers on top",
    )

    # support_interface_bottom_layers
    # Number of support interface layers on bottom
    support_interface_bottom_layers: int | None = Field(
        default=None,
        ge=0,
        description="Number of support interface layers on bottom",
    )

    # support_base_pattern
    # Pattern for support base
    support_base_pattern: SupportBasePattern | None = Field(
        default=None, description="Pattern for support base"
    )

    # support_base_pattern_spacing (mm)
    # Spacing between support pattern lines
    support_base_pattern_spacing: float | None = Field(
        default=None, gt=0, description="Spacing between support pattern lines"
    )

    # support_interface_speed (mm/s)
    # Speed for support interface
    support_interface_speed: float | None = Field(
        default=None, ge=1, description="Speed for support interface in mm/s"
    )

    # support_interface_spacing (mm)
    # Spacing of support interface lines
    support_interface_spacing: float | None = Field(
        default=None, ge=0, description="Spacing of support interface lines"
    )

    # support_interface_pattern
    # Pattern for support interface
    support_interface_pattern: SupportInterfacePattern | None = Field(
        default=None, description="Pattern for support interface"
    )

    # support_object_xy_distance (mm)
    # XY distance between support and object
    support_object_xy_distance: float | None = Field(
        default=None, ge=0, description="XY distance between support and object"
    )

    # support_critical_regions_only
    # Only support critical regions
    support_critical_regions_only: bool | None = Field(
        default=None, description="Only support critical regions"
    )

    # support_remove_small_overhang
    # Remove small overhang regions from support
    support_remove_small_overhang: bool | None = Field(
        default=None, description="Remove small overhang regions from support"
    )

    # tree_support_branch_angle (degrees)
    # Branch angle for tree supports
    tree_support_branch_angle: float | None = Field(
        default=None, ge=0, le=90, description="Branch angle for tree supports"
    )

    # tree_support_branch_diameter (mm)
    # Branch diameter for tree supports
    tree_support_branch_diameter: float | None = Field(
        default=None, gt=0, description="Branch diameter for tree supports"
    )

    # tree_support_branch_distance (mm)
    # Branch distance for tree supports
    tree_support_branch_distance: float | None = Field(
        default=None, gt=0, description="Branch distance for tree supports"
    )

    # support_expansion (mm)
    # Expansion of support areas
    support_expansion: float | None = Field(
        default=None, ge=0, description="Expansion of support areas in mm"
    )

    # tree_support_wall_count
    # Number of walls for tree support branches
    tree_support_wall_count: int | None = Field(
        default=None,
        ge=0,
        description="Number of walls for tree support branches",
    )

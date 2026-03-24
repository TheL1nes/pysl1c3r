from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["InfillOptions"]

# OrcaSlicer surface patterns (top/bottom)
OrcaSurfacePattern = Literal[
    "rectilinear",
    "monotonic",
    "monotonic_line",
    "aligned_rectilinear",
    "concentric",
    "hilbertcurve",
    "archimedeanspiral",
    "octagramspiral",
]

# OrcaSlicer infill patterns
OrcaInfillPattern = Literal[
    "grid",
    "line",
    "cubic",
    "triangles",
    "tri-hexagon",
    "gyroid",
    "honeycomb",
    "3dhoneycomb",
    "adaptivecubic",
    "alignedrectilinear",
    "rectilinear",
    "concentric",
    "crosshatch",
    "lightning",
    "supportcubic",
]


class InfillOptions(BaseOrcaSlicerProcessOptions):
    """Infill settings for OrcaSlicer process configuration."""

    # sparse_infill_density (%)
    # Density of sparse infill as percentage string (e.g., "15%")
    sparse_infill_density: str | None = Field(
        default=None,
        pattern=r"^\d+%$",
        description="Sparse infill density as percentage (e.g., '15%')",
    )

    # sparse_infill_pattern
    # Pattern used for sparse infill
    sparse_infill_pattern: OrcaInfillPattern | None = Field(
        default=None, description="Pattern for sparse infill"
    )

    # infill_direction (degrees)
    # Angle of infill lines
    infill_direction: int | None = Field(
        default=None, ge=0, lt=360, description="Infill angle in degrees"
    )

    # infill_wall_overlap (%)
    # Overlap between infill and perimeters as percentage string
    infill_wall_overlap: str | None = Field(
        default=None,
        pattern=r"^\d+%$",
        description="Infill/wall overlap as percentage",
    )

    # sparse_infill_line_width (mm)
    # Line width for sparse infill
    sparse_infill_line_width: float | None = Field(
        default=None, gt=0, description="Line width for sparse infill in mm"
    )

    # infill_combination (layers)
    # Number of layers to combine for infill
    infill_combination: int | None = Field(
        default=None, ge=0, description="Number of layers to combine for infill"
    )

    # internal_solid_infill_pattern
    # Pattern used for internal solid infill
    internal_solid_infill_pattern: str | None = Field(
        default=None, description="Pattern for internal solid infill"
    )

    # minimum_sparse_infill_area (mm^2)
    # Minimum area for sparse infill
    minimum_sparse_infill_area: float | None = Field(
        default=None, ge=0, description="Minimum area for sparse infill in mm^2"
    )

    # infill_anchor (% or mm)
    # Length of infill anchor
    infill_anchor: str | None = Field(
        default=None, description="Length of infill anchor (% or mm)"
    )

    # infill_anchor_max (mm)
    # Maximum length of infill anchor
    infill_anchor_max: int | None = Field(
        default=None, ge=0, description="Maximum length of infill anchor in mm"
    )

    # top_surface_pattern
    # Pattern for top surface
    top_surface_pattern: OrcaSurfacePattern | None = Field(
        default=None, description="Pattern for top surface"
    )

    # bottom_surface_pattern
    # Pattern for bottom surface
    bottom_surface_pattern: OrcaSurfacePattern | None = Field(
        default=None, description="Pattern for bottom surface"
    )

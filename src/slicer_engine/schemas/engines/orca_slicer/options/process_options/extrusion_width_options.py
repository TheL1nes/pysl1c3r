from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["ExtrusionWidthOptions"]


class ExtrusionWidthOptions(BaseOrcaSlicerProcessOptions):
    """Extrusion width settings for OrcaSlicer process configuration."""

    # line_width (mm)
    # Default line width
    line_width: float | None = Field(
        default=None, gt=0, description="Default line width in mm"
    )

    # outer_wall_line_width (mm)
    # Line width for outer walls
    outer_wall_line_width: float | None = Field(
        default=None, gt=0, description="Outer wall line width in mm"
    )

    # inner_wall_line_width (mm)
    # Line width for inner walls
    inner_wall_line_width: float | None = Field(
        default=None, gt=0, description="Inner wall line width in mm"
    )

    # sparse_infill_line_width (mm)
    # Line width for sparse infill
    sparse_infill_line_width: float | None = Field(
        default=None, gt=0, description="Sparse infill line width in mm"
    )

    # internal_solid_infill_line_width (mm)
    # Line width for internal solid infill
    internal_solid_infill_line_width: float | None = Field(
        default=None, gt=0, description="Internal solid infill line width in mm"
    )

    # top_surface_line_width (mm)
    # Line width for top surfaces
    top_surface_line_width: float | None = Field(
        default=None, gt=0, description="Top surface line width in mm"
    )

    # support_line_width (mm)
    # Line width for support material
    support_line_width: float | None = Field(
        default=None, gt=0, description="Support line width in mm"
    )

    # initial_layer_line_width (mm)
    # Line width for the first layer
    initial_layer_line_width: float | None = Field(
        default=None, gt=0, description="First layer line width in mm"
    )

from typing import Literal

from pydantic import AliasChoices, Field

from slicer_engine.core import BaseOrcaSlicerProcessOptions

__all__ = ["FuzzySkinOptions"]

FuzzySkinType = Literal["none", "external", "all", "allwalls"]


class FuzzySkinOptions(BaseOrcaSlicerProcessOptions):
    """Fuzzy skin settings for OrcaSlicer process configuration."""

    # fuzzy_skin
    # Type of fuzzy skin effect
    fuzzy_skin: FuzzySkinType | None = Field(
        default=None, description="Fuzzy skin type"
    )

    # Orca uses fuzzy_skin_point_distance; keep the existing Python field name.
    # Distance between fuzzy skin points
    fuzzy_skin_point_dist: float | None = Field(
        default=None,
        gt=0,
        validation_alias=AliasChoices(
            "fuzzy_skin_point_dist", "fuzzy_skin_point_distance"
        ),
        serialization_alias="fuzzy_skin_point_distance",
        description="Distance between fuzzy skin points in mm",
    )

    # fuzzy_skin_thickness (mm)
    # Thickness of fuzzy skin effect
    fuzzy_skin_thickness: float | None = Field(
        default=None, gt=0, description="Thickness of fuzzy skin in mm"
    )

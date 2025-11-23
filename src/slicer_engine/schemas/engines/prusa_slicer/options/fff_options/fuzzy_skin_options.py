from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["FuzzySkinOptions"]


class FuzzySkinOptions(BasePrusaSlicerOptions):
    # --fuzzy-skin
    # Fuzzy skin type. Options: none, external, all; default: none
    fuzzy_skin: Literal["none", "external", "all"] | None = None

    # --fuzzy-skin-point-dist N
    # Distance between fuzzy skin points along the perimeter. Smaller distance = more points. (mm, default: 0.8)
    fuzzy_skin_point_dist: float | None = None

    # --fuzzy-skin-thickness N
    # Maximum offset distance for each skin point, perpendicular to the perimeter wall. (mm, default: 0.3)
    fuzzy_skin_thickness: float | None = None

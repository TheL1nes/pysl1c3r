from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["IroningOptions"]


class IroningOptions(BasePrusaSlicerOptions):
    # --ironing
    # Enable ironing of the top layers with the hot print head for a smooth surface.
    ironing: bool = False

    # --ironing-flowrate
    # Percent of flow rate relative to object's normal layer height. (%, default: 15)
    ironing_flowrate: float | None = None

    # --ironing-spacing N
    # Distance between ironing lines. (mm, default: 0.1)
    ironing_spacing: float | None = None

    # --ironing-type
    # Ironing Type. Options: top, topmost, solid; default: top
    ironing_type: Literal["top", "topmost", "solid"] | None = None

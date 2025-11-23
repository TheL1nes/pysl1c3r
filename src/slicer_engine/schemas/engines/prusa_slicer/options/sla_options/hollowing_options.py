from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["HollowingOptions"]


class HollowingOptions(BasePrusaSlicerOptions):
    # --hollowing-closing-distance N
    # Hollowing is done in two steps: first a deeper interior is calculated
    # (offset + closing distance), then inflated back to the specified offset.
    # Larger values → more rounded internal cavities.
    # 0 → interior closely matches exterior.
    # (mm, default: 2)
    hollowing_closing_distance: float | None = None

    # --hollowing-enable
    # Enable hollowing of the model (empties interior)
    hollowing_enable: bool = False

    # --hollowing-min-thickness N
    # Minimum wall thickness for hollowed models. (mm, default: 3)
    hollowing_min_thickness: float | None = None

    # --hollowing-quality N
    # Tradeoff between accuracy and performance.
    # Lower values may cause artifacts. (default: 0.5)
    hollowing_quality: float | None = None

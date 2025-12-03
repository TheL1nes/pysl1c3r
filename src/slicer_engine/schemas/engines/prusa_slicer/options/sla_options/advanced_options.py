from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["AdvancedOptions"]


class AdvancedOptions(BasePrusaSlicerOptions):
    # --elefant-foot-compensation N
    # Shrinks the first layer in XY to compensate for elephant foot. (mm, default: 0)
    elefant_foot_compensation: float | None = None

    # --elefant-foot-min-width N
    # Minimum width of features to preserve during elephant foot compensation. (mm, default: 0.2)
    elefant_foot_min_width: float | None = None

    # --zcorrection-layers N
    # Number of layers that will undergo Z-correction to avoid cross-layer bleed. (default: 0)
    zcorrection_layers: int | None = None

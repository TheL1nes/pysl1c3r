from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["BedMiscOptions"]


class BedMiscOptions(BasePrusaSlicerOptions):
    # --bed-custom-model ABCD
    bed_custom_model: str | None = None

    # --bed-custom-texture ABCD
    bed_custom_texture: str | None = None

    # --bed-shape
    # Custom bed shape; default: 0x0,200x0,200x200,0x200
    bed_shape: str | None = None

    # --bed-temperature N
    # Bed temperature after first layer (°C). Zero disables bed temperature control. Default: 0
    bed_temperature: int | None = None

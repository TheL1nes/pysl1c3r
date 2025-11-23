from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["FirstLayerMiscOptions"]


class FirstLayerMiscOptions(BasePrusaSlicerOptions):
    # First layer acceleration (mm/s², default: 0). 0 = disabled.
    first_layer_acceleration: float | None = None

    # First layer acceleration above raft (mm/s², default: 0). 0 = disabled.
    first_layer_acceleration_over_raft: float | None = None

    # Heated bed temperature for first layer (°C, default: 0). 0 = disabled.
    first_layer_bed_temperature: float | None = None

    # Solid infill speed for first layer (mm/s or %, default: 0). 0 = use "First layer speed" value.
    first_layer_infill_speed: float | None = None

    # Overall first layer print speed (mm/s or %, default: 30)
    first_layer_speed: float | None = None

    # First layer speed above raft (mm/s or %, default: 30)
    first_layer_speed_over_raft: float | None = None

    # Nozzle temperature for first layer (°C, default: 200). 0 = disabled
    first_layer_temperature: float | None = None

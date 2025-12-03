from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["RetractMiscOptions"]


class RetractMiscOptions(BasePrusaSlicerOptions):
    # --retract-before-travel N
    # Retraction not triggered for travel moves shorter than this length. (mm, default: 2)
    retract_before_travel: float | None = Field(ge=0)

    # --retract-before-wipe
    # Quick retract before wipe movement with Bowden extruders. (%, default: 0)
    retract_before_wipe: float | None = Field(ge=0)

    # --retract-layer-change
    # Enforce retraction whenever a Z move occurs. 0 = disabled. (default: 0)
    retract_layer_change: int | None = Field(ge=0)

    # --retract-length N
    # Retraction distance when triggered. Measured on raw filament. Zero = disable. (mm, default: 2)
    retract_length: float | None = None

    # --retract-length-toolchange N
    # Retraction distance before tool change. Measured on raw filament. Zero = disable. (mm, default: 10)
    retract_length_toolchange: float | None = None

    # --retract-lift N
    # Lift height before travel. (mm, default: 0)
    retract_lift: float | None = None

    # --retract-lift-above N
    # Apply Z lift only above specified Z. (mm, default: 0)
    retract_lift_above: float | None = None

    # --retract-lift-below N
    # Apply Z lift only below specified Z. (mm, default: 0)
    retract_lift_below: float | None = None

    # --retract-restart-extra N
    # Additional filament pushed after travel retraction. Rarely needed. (mm, default: 0)
    retract_restart_extra: float | None = None

    # --retract-restart-extra-toolchange N
    # Additional filament pushed after retraction on tool change. (mm, default: 0)
    retract_restart_extra_toolchange: float | None = None

    # --retract-speed N
    # Retraction speed (applies to extruder motor). (mm/s, default: 40)
    retract_speed: float | None = Field(ge=0)

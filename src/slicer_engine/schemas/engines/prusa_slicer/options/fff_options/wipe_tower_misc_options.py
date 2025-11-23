from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["WipeTowerMiscTowerOptions"]


class WipeTowerMiscTowerOptions(BasePrusaSlicerOptions):
    # --wipe-tower
    # Use wipe tower for multi-material prints.
    wipe_tower: bool = False

    # --wipe-tower-acceleration N
    # Acceleration used for wipe tower. Zero = disable. (mm/s², default: 0)
    wipe_tower_acceleration: float | None = Field(ge=0)

    # --wipe-tower-bridging N
    # Max distance between supports on sparse infill sections. (mm, default: 10)
    wipe_tower_bridging: float | None = Field(ge=0)

    # --wipe-tower-brim-width N
    # Wipe tower brim width. (mm, default: 2)
    wipe_tower_brim_width: float | None = Field(ge=0)

    # --wipe-tower-cone-angle N
    # Apex angle of wipe tower cone. Larger = wider base. (°, default: 0)
    wipe_tower_cone_angle: float | None = None

    # --wipe-tower-extra-flow
    # Extra flow for purge lines on wipe tower. (%, default: 100)
    wipe_tower_extra_flow: float | None = Field(ge=0, le=100)

    # --wipe-tower-extra-spacing
    # Spacing of purge lines on wipe tower. (%, default: 100)
    wipe_tower_extra_spacing: float | None = Field(ge=0, le=100)

    # --wipe-tower-no-sparse-layers
    # Do not print wipe tower on layers without toolchanges.
    wipe_tower_no_sparse_layers: bool = False

    # --wipe-tower-width N
    # Width of wipe tower. (mm, default: 60)
    wipe_tower_width: float | None = Field(ge=0)

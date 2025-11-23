from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["PadOptions"]


class PadOptions(BasePrusaSlicerOptions):
    # --pad-around-object
    # Create pad around object and ignore support elevation.
    pad_around_object: bool = False

    # --pad-around-object-everywhere
    # Force pad around object everywhere.
    pad_around_object_everywhere: bool = False

    # --pad-brim-size N
    # How far the pad extends around the geometry. (mm, default: 1.6)
    pad_brim_size: float | None = None

    # --pad-enable
    # Add a pad underneath the supported model.
    pad_enable: bool = False

    # --pad-max-merge-distance N
    # Max distance between pad centers before merging into one pad. (mm, default: 50)
    pad_max_merge_distance: float | None = None

    # --pad-object-connector-penetration N
    # Penetration depth of connector sticks into the model body. (mm, default: 0.3)
    pad_object_connector_penetration: float | None = None

    # --pad-object-connector-stride N
    # Distance between connector sticks linking object and pad. (mm, default: 10)
    pad_object_connector_stride: float | None = None

    # --pad-object-connector-width N
    # Width of connector sticks linking object and pad. (mm, default: 0.5)
    pad_object_connector_width: float | None = None

    # --pad-object-gap N
    # Gap between model bottom and pad in zero-elevation mode. (mm, default: 1)
    pad_object_gap: float | None = None

    # --pad-wall-height N
    # Depth of generated pad cavity; zero to disable. (mm, default: 0)
    pad_wall_height: float | None = None

    # --pad-wall-slope N
    # Slope of pad wall relative to bed plane. 90° = vertical walls. (°, default: 90)
    pad_wall_slope: float | None = None

    # --pad-wall-thickness N
    # Thickness of pad walls and optional cavity walls. (mm, default: 2)
    pad_wall_thickness: float | None = None

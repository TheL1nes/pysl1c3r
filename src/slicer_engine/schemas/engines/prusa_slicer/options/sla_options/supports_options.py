from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["SupportsOptions"]


class SupportsOptions(BasePrusaSlicerOptions):
    # --branchingsupport-base-diameter N
    # Diameter of the pillar base (mm, default: 4)
    branchingsupport_base_diameter: float | None = None

    # --branchingsupport-base-height N
    # Height of the pillar base cone (mm, default: 1)
    branchingsupport_base_height: float | None = None

    # --branchingsupport-base-safety-distance N
    # Minimum distance of the pillar base from model (mm, default: 1)
    branchingsupport_base_safety_distance: float | None = None

    # --branchingsupport-buildplate-only
    # Only create support that touches the build plate
    branchingsupport_buildplate_only: bool = False

    # --branchingsupport-critical-angle N
    # Default angle for connecting supports (°, default: 45)
    branchingsupport_critical_angle: float | None = None

    # --branchingsupport-head-front-diameter N
    # Diameter of the head's pointing side (mm, default: 0.4)
    branchingsupport_head_front_diameter: float | None = None

    # --branchingsupport-head-penetration N
    # Depth the pinhead penetrates model surface (mm, default: 0.2)
    branchingsupport_head_penetration: float | None = None

    # --branchingsupport-head-width N
    # Distance from back sphere center → front sphere center (mm, default: 1)
    branchingsupport_head_width: float | None = None

    # --branchingsupport-max-bridge-length N
    # Maximum bridge length (mm, default: 5)
    branchingsupport_max_bridge_length: float | None = None

    # --branchingsupport-max-pillar-link-distance N
    # Maximum linking distance between pillars (mm, default: 10)
    branchingsupport_max_pillar_link_distance: float | None = None

    # --branchingsupport-max-weight-on-model N
    # Max subtree weight allowed to terminate on the model (mm, default: 10)
    branchingsupport_max_weight_on_model: float | None = None

    # --branchingsupport-object-elevation N
    # Object elevation by supports (mm, default: 5)
    branchingsupport_object_elevation: float | None = None

    # --branchingsupport-pillar-diameter N
    # Diameter of support pillars (mm, default: 1)
    branchingsupport_pillar_diameter: float | None = None

    # --branchingsupport-pillar-widening-factor N
    # Factor for pillar widening from merges (default: 0.5)
    branchingsupport_pillar_widening_factor: float | None = None

    # --branchingsupport-small-pillar-diameter-percent
    # Percent size of small pillars relative to normal diameter (%, default: 50)
    branchingsupport_small_pillar_diameter_percent: float | None = None

    # ---------------------------------------------
    # STANDARD SUPPORT PARAMETERS (non-branching)
    # ---------------------------------------------

    # --support-base-diameter N
    support_base_diameter: float | None = None

    # --support-base-height N
    support_base_height: float | None = None

    # --support-base-safety-distance N
    support_base_safety_distance: float | None = None

    # --support-buildplate-only
    support_buildplate_only: bool = False

    # --support-critical-angle N
    support_critical_angle: float | None = None

    # --support-enforcers-only
    # Only generate supports where support enforcers exist
    support_enforcers_only: bool = False

    # --support-head-front-diameter N
    support_head_front_diameter: float | None = None

    # --support-head-penetration N
    support_head_penetration: float | None = None

    # --support-head-width N
    support_head_width: float | None = None

    # --support-max-bridge-length N
    support_max_bridge_length: float | None = None

    # --support-max-pillar-link-distance N
    support_max_pillar_link_distance: float | None = None

    # --support-max-weight-on-model N
    support_max_weight_on_model: float | None = None

    # --support-object-elevation N
    support_object_elevation: float | None = None

    # --support-pillar-diameter N
    support_pillar_diameter: float | None = None

    # --support-pillar-widening-factor N
    support_pillar_widening_factor: float | None = None

    # --support-points-density-relative N
    # Relative density of support points (%, default: 100)
    support_points_density_relative: float | None = None

    # --support-small-pillar-diameter-percent
    support_small_pillar_diameter_percent: float | None = None

    # --supports-enable
    # Generate supports for models
    supports_enable: bool = False

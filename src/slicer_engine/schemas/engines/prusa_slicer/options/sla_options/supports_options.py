from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["SupportsOptions"]


class SupportsOptions(BasePrusaSlicerOptions):
    # --branchingsupport-base-diameter N
    # Diameter of the pillar base (mm, default: 4)
    branchingsupport_base_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Diameter of branching support pillar base (mm)",
    )

    # --branchingsupport-base-height N
    # Height of the pillar base cone (mm, default: 1)
    branchingsupport_base_height: float | None = Field(
        default=None,
        ge=0,
        description="Height of branching support pillar base cone (mm)",
    )

    # --branchingsupport-base-safety-distance N
    # Minimum distance of the pillar base from model (mm, default: 1)
    branchingsupport_base_safety_distance: float | None = Field(
        default=None,
        ge=0,
        description="Minimum distance of branching support base from model (mm)",
    )

    # --branchingsupport-buildplate-only
    # Only create support that touches the build plate
    branchingsupport_buildplate_only: bool = False

    # --branchingsupport-critical-angle N
    # Default angle for connecting supports (°, default: 45)
    branchingsupport_critical_angle: float | None = Field(
        default=None,
        ge=0,
        le=90,
        description="Angle for connecting branching supports (°)",
    )

    # --branchingsupport-head-front-diameter N
    # Diameter of the head's pointing side (mm, default: 0.4)
    branchingsupport_head_front_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Branching support head front diameter (mm)",
    )

    # --branchingsupport-head-penetration N
    # Depth the pinhead penetrates model surface (mm, default: 0.2)
    branchingsupport_head_penetration: float | None = Field(
        default=None,
        ge=0,
        description="Depth pinhead penetrates model surface (mm)",
    )

    # --branchingsupport-head-width N
    # Distance from back sphere center → front sphere center (mm, default: 1)
    branchingsupport_head_width: float | None = Field(
        default=None, ge=0, description="Branching support head width (mm)"
    )

    # --branchingsupport-max-bridge-length N
    # Maximum bridge length (mm, default: 5)
    branchingsupport_max_bridge_length: float | None = Field(
        default=None,
        ge=0,
        description="Maximum branching support bridge length (mm)",
    )

    # --branchingsupport-max-pillar-link-distance N
    # Maximum linking distance between pillars (mm, default: 10)
    branchingsupport_max_pillar_link_distance: float | None = Field(
        default=None,
        ge=0,
        description="Maximum linking distance between branching pillars (mm)",
    )

    # --branchingsupport-max-weight-on-model N
    # Max subtree weight allowed to terminate on the model (mm, default: 10)
    branchingsupport_max_weight_on_model: float | None = Field(
        default=None,
        ge=0,
        description="Max subtree weight allowed to terminate on model (mm)",
    )

    # --branchingsupport-object-elevation N
    # Object elevation by supports (mm, default: 5)
    branchingsupport_object_elevation: float | None = Field(
        default=None,
        ge=0,
        description="Object elevation above build plate (mm)",
    )

    # --branchingsupport-pillar-diameter N
    # Diameter of support pillars (mm, default: 1)
    branchingsupport_pillar_diameter: float | None = Field(
        default=None, ge=0, description="Branching support pillar diameter (mm)"
    )

    # --branchingsupport-pillar-widening-factor N
    # Factor for pillar widening from merges (default: 0.5)
    branchingsupport_pillar_widening_factor: float | None = Field(
        default=None, ge=0, description="Factor for pillar widening at merges"
    )

    # --branchingsupport-small-pillar-diameter-percent
    # Percent size of small pillars relative to normal diameter (%, default: 50)
    branchingsupport_small_pillar_diameter_percent: float | None = Field(
        default=None,
        ge=0,
        description="Small branching pillar size relative to normal diameter (%)",
    )

    # ---------------------------------------------
    # STANDARD SUPPORT PARAMETERS (non-branching)
    # ---------------------------------------------

    # --support-base-diameter N
    support_base_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Diameter of standard support pillar base (mm)",
    )

    # --support-base-height N
    support_base_height: float | None = Field(
        default=None,
        ge=0,
        description="Height of standard support pillar base cone (mm)",
    )

    # --support-base-safety-distance N
    support_base_safety_distance: float | None = Field(
        default=None,
        ge=0,
        description="Minimum distance of support base from model (mm)",
    )

    # --support-buildplate-only
    support_buildplate_only: bool = False

    # --support-critical-angle N
    support_critical_angle: float | None = Field(
        default=None,
        ge=0,
        le=90,
        description="Angle for connecting standard supports (°)",
    )

    # --support-enforcers-only
    # Only generate supports where support enforcers exist
    support_enforcers_only: bool = False

    # --support-head-front-diameter N
    support_head_front_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Standard support head front diameter (mm)",
    )

    # --support-head-penetration N
    support_head_penetration: float | None = Field(
        default=None,
        ge=0,
        description="Depth pinhead penetrates model surface (mm)",
    )

    # --support-head-width N
    support_head_width: float | None = Field(
        default=None, ge=0, description="Standard support head width (mm)"
    )

    # --support-max-bridge-length N
    support_max_bridge_length: float | None = Field(
        default=None,
        ge=0,
        description="Maximum standard support bridge length (mm)",
    )

    # --support-max-pillar-link-distance N
    support_max_pillar_link_distance: float | None = Field(
        default=None,
        ge=0,
        description="Maximum linking distance between standard pillars (mm)",
    )

    # --support-max-weight-on-model N
    support_max_weight_on_model: float | None = Field(
        default=None,
        ge=0,
        description="Max support weight allowed to terminate on model (mm)",
    )

    # --support-object-elevation N
    support_object_elevation: float | None = Field(
        default=None,
        ge=0,
        description="Object elevation above build plate by standard supports (mm)",
    )

    # --support-pillar-diameter N
    support_pillar_diameter: float | None = Field(
        default=None, ge=0, description="Standard support pillar diameter (mm)"
    )

    # --support-pillar-widening-factor N
    support_pillar_widening_factor: float | None = Field(
        default=None,
        ge=0,
        description="Factor for standard pillar widening at merges",
    )

    # --support-points-density-relative N
    # Relative density of support points (%, default: 100)
    support_points_density_relative: float | None = Field(
        default=None, ge=0, description="Relative density of support points (%)"
    )

    # --support-small-pillar-diameter-percent
    support_small_pillar_diameter_percent: float | None = Field(
        default=None,
        ge=0,
        description="Small standard pillar size relative to normal diameter (%)",
    )

    # --supports-enable
    # Generate supports for models
    supports_enable: bool = False

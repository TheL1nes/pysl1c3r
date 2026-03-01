from typing import Literal

from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["SupportMaterialOptions"]


class SupportMaterialOptions(BasePrusaSlicerOptions):
    # --dont-support-bridges
    # Experimental option for preventing support material from being generated under bridged areas.
    dont_support_bridges: bool = False

    # --raft-contact-distance N
    # The vertical distance between object and raft. Ignored for soluble interface. (mm, default: 0.1)
    raft_contact_distance: float | None = Field(
        default=None,
        ge=0,
        description="Vertical distance between object and raft (mm)",
    )

    # --raft-expansion N
    # Expansion of the raft in XY plane for better stability. (mm, default: 1.5)
    raft_expansion: float | None = Field(
        default=None, ge=0, description="Raft XY expansion for stability (mm)"
    )

    # --raft-first-layer-density
    # Density of the first raft or support layer. (%, default: 90%)
    raft_first_layer_density: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Density of first raft/support layer (%)",
    )

    # --raft-first-layer-expansion N
    # Expansion of the first raft or support layer to improve adhesion to print bed. (mm, default: 3)
    raft_first_layer_expansion: float | None = Field(
        default=None,
        ge=0,
        description="Expansion of first raft/support layer (mm)",
    )

    # --raft-layers N
    # The object will be raised by this number of layers, and support material will be generated under it. (layers, default: 0)
    raft_layers: int | None = Field(
        default=None, ge=0, description="Number of raft layers (raises object)"
    )

    # --support-material
    # Enable support material generation.
    support_material: bool = False

    # --support-material-angle N
    # Rotate support material pattern on the horizontal plane. (°, default: 0)
    support_material_angle: float | None = Field(
        default=None,
        ge=0,
        le=360,
        description="Support material pattern rotation angle (°)",
    )

    # --support-material-auto
    # If checked, supports will be generated automatically based on the overhang threshold.
    # If unchecked, supports will be generated inside "Support Enforcer" volumes only.
    support_material_auto: bool = False

    # --support-material-bottom-contact-distance N
    # Vertical distance between object top surface and support material interface.
    # If set to zero, support_material_contact_distance will be used for both top and bottom. (mm, default: 0)
    support_material_bottom_contact_distance: float | None = Field(
        default=None,
        ge=0,
        description="Vertical distance between object top and support interface (mm)",
    )

    # --support-material-bottom-interface-layers N
    # Number of interface layers between object and support material. Set -1 to use support_material_interface_layers. (layers, default: -1)
    support_material_bottom_interface_layers: int | None = None

    # --support-material-buildplate-only
    # Only create support if it lies on a build plate. Don't create support on a print.
    support_material_buildplate_only: bool = False

    # --support-material-closing-radius N
    # For snug supports, merge support regions using morphological closing. Gaps smaller than this will be filled. (mm, default: 2)
    support_material_closing_radius: float | None = Field(
        default=None,
        ge=0,
        description="Morphological closing radius for snug supports (mm)",
    )

    # --support-material-contact-distance N
    # Vertical distance between object and support material interface. Setting to 0 prevents bridge flow for first object layer. (mm, default: 0.2)
    support_material_contact_distance: float | None = Field(
        default=None,
        ge=0,
        description="Vertical distance between object and support interface (mm)",
    )

    # --support-material-enforce-layers N
    # Generate support material for the specified number of layers from bottom regardless of normal support or angle threshold. (layers, default: 0)
    support_material_enforce_layers: int | None = Field(
        default=None,
        ge=0,
        description="Always generate support for this many bottom layers",
    )

    # --support-material-interface-contact-loops
    # Cover the top contact layer of supports with loops. Disabled by default.
    support_material_interface_contact_loops: bool = False

    # --support-material-interface-layers N
    # Number of interface layers between object and support material. (layers, default: 3)
    support_material_interface_layers: int | None = Field(
        default=None,
        ge=0,
        description="Number of interface layers between object and support",
    )

    # --support-material-interface-pattern
    # Pattern used to generate support interface. (auto, rectilinear, concentric; default: rectilinear)
    support_material_interface_pattern: (
        Literal["auto", "rectilinear", "concentric"] | None
    ) = None

    # --support-material-interface-spacing N
    # Spacing between interface lines. Zero gives a solid interface. (mm, default: 0)
    support_material_interface_spacing: float | None = Field(
        default=None,
        ge=0,
        description="Spacing between support interface lines (mm, 0 = solid)",
    )

    # --support-material-interface-speed N
    # Speed for printing support interface layers. Can be a percentage of support material speed. (mm/s or %, default: 100)
    support_material_interface_speed: float | None = Field(
        default=None,
        ge=0,
        description="Support interface printing speed (mm/s or %)",
    )

    # --support-material-pattern
    # Pattern used to generate support material. (rectilinear, rectilinear-grid, honeycomb; default: rectilinear)
    support_material_pattern: (
        Literal["rectilinear", "rectilinear-grid", "honeycomb"] | None
    ) = None

    # --support-material-spacing N
    # Spacing between support material lines. (mm, default: 2.5)
    support_material_spacing: float | None = Field(
        default=None,
        ge=0,
        description="Spacing between support material lines (mm)",
    )

    # --support-material-speed N
    # Speed for printing support material. (mm/s, default: 60)
    support_material_speed: float | None = Field(
        default=None, ge=0, description="Support material printing speed (mm/s)"
    )

    # --support-material-style
    # Style/shape of support towers. grid = stable, snug = material-saving, organic = variable. (grid, snug, organic; default: grid)
    support_material_style: Literal["grid", "snug", "organic"] | None = None

    # --support-material-synchronize-layers
    # Synchronize support layers with object layers (useful for multi-material printers). Requires top contact Z distance = 0.
    support_material_synchronize_layers: bool = False

    # --support-material-threshold N
    # Supports are not generated for overhangs with slope above this threshold. 0 = auto. (°, default: 0)
    support_material_threshold: float | None = Field(
        default=None,
        ge=0,
        description="Overhang angle threshold for support generation (°, 0 = auto)",
    )

    # --support-material-with-sheath
    # Add a sheath (single perimeter line) around base support to improve reliability.
    support_material_with_sheath: bool = False

    # --support-material-xy-spacing N
    # XY separation between object and support. Can be % of external perimeter width. (mm or %, default: 50)
    support_material_xy_spacing: float | None = Field(
        default=None,
        ge=0,
        description="XY separation between object and support (mm or %)",
    )

    # --support-tree-angle N
    # Maximum angle of tree branches when avoiding the model. Lower = vertical/stable, higher = more reach. (°, default: 40)
    support_tree_angle: float | None = Field(
        default=None,
        ge=0,
        le=90,
        description="Maximum angle of organic support tree branches (°)",
    )

    # --support-tree-angle-slow N
    # Preferred angle of tree branches when they do not avoid the model. (°, default: 25)
    support_tree_angle_slow: float | None = Field(
        default=None,
        ge=0,
        le=90,
        description="Preferred angle of organic support tree branches (°)",
    )

    # --support-tree-branch-diameter N
    # Diameter of thinnest branches of organic support. Branches toward base are thicker. (mm, default: 2)
    support_tree_branch_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Thinnest branch diameter of organic support (mm)",
    )

    # --support-tree-branch-diameter-angle N
    # Angle of branches' diameter as they thicken toward bottom. 0 = uniform thickness. (°, default: 5)
    support_tree_branch_diameter_angle: float | None = Field(
        default=None,
        ge=0,
        description="Branch diameter thickening angle (°, 0 = uniform)",
    )

    # --support-tree-branch-diameter-double-wall N
    # Branches with area larger than circle of this diameter get double walls. 0 = no double walls. (mm, default: 3)
    support_tree_branch_diameter_double_wall: int | None = Field(
        default=None,
        ge=0,
        description="Min branch diameter for double-wall branches (mm, 0 = disabled)",
    )

    # --support-tree-branch-distance N
    # Distance between branches touching the model. Smaller = more contact, harder removal. (default: 1)
    support_tree_branch_distance: float | None = Field(
        default=None,
        ge=0,
        description="Distance between branches touching the model",
    )

    # --support-tree-tip-diameter N
    # Branch tip diameter for organic supports. (mm, default: 0.8)
    support_tree_tip_diameter: float | None = Field(
        default=None,
        ge=0,
        description="Branch tip diameter for organic supports (mm)",
    )

    # --support-tree-top-rate
    # Adjust density of support tips. Higher = better overhangs but harder removal. Use top support interfaces for dense needs. (%, default: 15)
    support_tree_top_rate: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Density of organic support tips (%)",
    )

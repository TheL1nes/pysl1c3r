from typing import Literal

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["AdvancedOptions"]


class AdvancedOptions(BasePrusaSlicerOptions):
    # --bridge-flow-ratio N
    # Factor affecting the amount of plastic for bridging. (default: 1)
    bridge_flow_ratio: float | None = None

    # --elefant-foot-compensation N
    # Shrinks first layer in XY to compensate for Elephant Foot effect. (mm, default: 0)
    elefant_foot_compensation: float | None = None

    # --infill-anchor N
    # Length of perimeter segment to anchor infill lines. 0 disables anchoring. (mm or %, default: 600)
    infill_anchor: float | None = None

    # --infill-anchor-max N
    # Maximum length of perimeter segment for anchoring infill. 0 disables. (mm or %, default: 50)
    infill_anchor_max: float | None = None

    # --infill-overlap N
    # Additional overlap between infill and perimeters for better bonding. (mm or %, default: 25)
    infill_overlap: float | None = None

    # --interlocking-beam
    # Generate interlocking beam structure where different filaments touch.
    interlocking_beam: bool = False

    # --interlocking-beam-layer-count N
    # Number of layers for interlocking beams. (default: 2)
    interlocking_beam_layer_count: int | None = None

    # --interlocking-beam-width N
    # Width of interlocking structure beams. (mm, default: 0.8)
    interlocking_beam_width: float | None = None

    # --interlocking-boundary-avoidance N
    # Distance from outside of model where interlocking is not generated, in cells. (default: 2)
    interlocking_boundary_avoidance: int | None = None

    # --interlocking-depth N
    # Distance from filament boundary to generate interlocking structure, in cells. (default: 2)
    interlocking_depth: int | None = None

    # --interlocking-orientation N
    # Orientation of interlocking beams. (°, default: 22.5)
    interlocking_orientation: float | None = None

    # --min-bead-width N
    # Width of perimeter replacing thin features. Can be percentage. (mm or %, default: 85)
    min_bead_width: float | None = None

    # --min-feature-size N
    # Minimum thickness of thin features. Can be percentage. (mm or %, default: 25)
    min_feature_size: float | None = None

    # --mmu-segmented-region-interlocking-depth N
    # Interlocking depth of segmented region. Zero disables. (mm, default: 0)
    mmu_segmented_region_interlocking_depth: float | None = None

    # --mmu-segmented-region-max-width N
    # Maximum width of segmented region. Zero disables. (mm, default: 0)
    mmu_segmented_region_max_width: float | None = None

    # --slice-closing-radius N
    # Fills cracks smaller than 2x gap closing radius during mesh slicing. (mm, default: 0.049)
    slice_closing_radius: float | None = None

    # --slicing-mode
    # Slicing mode. Options: regular, even_odd, close_holes; default: regular
    slicing_mode: Literal["regular", "even_odd", "close_holes"] | None = None

    # --wall-distribution-count N
    # Number of perimeters counted from center for variation distribution. (default: 1)
    wall_distribution_count: int | None = None

    # --wall-transition-angle N
    # Angle to create transitions between perimeter counts. (°, default: 10)
    wall_transition_angle: float | None = None

    # --wall-transition-filter-deviation N
    # Margin to prevent frequent transitions between perimeter counts. Can be percentage. (mm or %, default: 25)
    wall_transition_filter_deviation: float | None = None

    # --wall-transition-length N
    # Space allotted for splitting/joining perimeter segments when transitioning. Can be percentage. (mm or %, default: 100)
    wall_transition_length: float | None = None

    # --xy-size-compensation N
    # Grow/shrink object in XY plane. Negative = inwards, positive = outwards. (mm, default: 0)
    xy_size_compensation: float | None = None

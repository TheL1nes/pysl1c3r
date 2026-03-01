from typing import Literal

from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["LayersAndPerimetersOptions"]


class LayersAndPerimetersOptions(BasePrusaSlicerOptions):
    # --avoid-crossing-perimeters-max-detour N
    # Maximum detour length for avoid crossing perimeters. If longer, avoid crossing is not applied.
    # Can be absolute or percentage of direct travel path. Zero = disabled. (mm or %, default: 0)
    avoid_crossing_perimeters_max_detour: float | None = None

    # --bottom-solid-layers N
    # Number of solid layers to generate on bottom surfaces. (default: 3)
    bottom_solid_layers: int | None = Field(
        default=None,
        ge=0,
        description="Number of solid layers on bottom surfaces",
    )

    # --bottom-solid-min-thickness N
    # Minimum thickness of bottom shell. Bottom solid layers may be increased if needed. (mm, default: 0)
    bottom_solid_min_thickness: float | None = Field(
        default=None, ge=0, description="Minimum thickness of bottom shell (mm)"
    )

    # --ensure-vertical-shell-thickness
    # Add solid infill near sloping surfaces to guarantee vertical shell thickness.
    # Options: disabled, partial, enabled; default: enabled
    ensure_vertical_shell_thickness: (
        Literal["disabled", "partial", "enabled"] | None
    ) = None

    # --external-perimeters-first
    # Print contour perimeters from outermost to innermost instead of default inverse order.
    external_perimeters_first: bool = False

    # --extra-perimeters
    # Add extra perimeters to support sloping walls until more than 70% of loop above is supported.
    extra_perimeters: bool = False

    # --extra-perimeters-on-overhangs
    # Detect overhangs where bridges cannot be anchored, and fill with extra perimeter paths.
    extra_perimeters_on_overhangs: bool = False

    # --first-layer-height N
    # Thicker first layer for low layer heights to improve adhesion. (mm, default: 0.35)
    first_layer_height: float | None = Field(
        default=None, gt=0, description="First layer height (mm)"
    )

    # --gap-fill-enabled
    # Enables filling of gaps between perimeters and inner-most perimeters & infill.
    gap_fill_enabled: bool = False

    # --interface-shells
    # Force generation of solid shells between adjacent materials/volumes (useful for multi-extruder prints).
    interface_shells: bool = False

    # --layer-height N
    # Controls the height of layers. Thinner layers = better accuracy but longer print. (mm, default: 0.3)
    layer_height: float | None = Field(
        default=None, gt=0, le=1.0, description="Layer height (mm)"
    )

    # --only-one-perimeter-first-layer
    # Use only one perimeter on the first layer.
    only_one_perimeter_first_layer: bool = False

    # --overhangs
    # Experimental: adjust flow for overhangs, apply bridge speed, and enable fan.
    overhangs: bool = False

    # --perimeter-generator
    # Perimeter engine. classic = constant width, arachne = variable width. Affects concentric infill. (classic, arachne; default: arachne)
    perimeter_generator: Literal["classic", "arachne"] | None = None

    # --perimeters N
    # Number of perimeters per layer. May increase automatically for sloping surfaces if Extra Perimeters enabled. (minimum, default: 3)
    perimeters: int | None = Field(
        default=None, ge=1, description="Number of perimeters per layer"
    )

    # --scarf-seam-entire-loop
    # Extend scarf around entire perimeter length.
    scarf_seam_entire_loop: bool = False

    # --scarf-seam-length N
    # Length of scarf joint. (mm, default: 20)
    scarf_seam_length: float | None = None

    # --scarf-seam-max-segment-length N
    # Maximum length of any scarf joint segment. (mm, default: 1)
    scarf_seam_max_segment_length: float | None = None

    # --scarf-seam-on-inner-perimeters
    # Use scarf joint on inner perimeters.
    scarf_seam_on_inner_perimeters: bool = False

    # --scarf-seam-only-on-smooth
    # Only use scarf joint on smooth perimeters.
    scarf_seam_only_on_smooth: bool = False

    # --scarf-seam-placement
    # Where to place scarf joint seam. Options: nowhere, contours, everywhere; default: nowhere
    scarf_seam_placement: (
        Literal["nowhere", "contours", "everywhere"] | None
    ) = None

    # --scarf-seam-start-height
    # Start height of scarf joint as fraction of current layer height. (%, default: 0)
    scarf_seam_start_height: float | None = None

    # --seam-position
    # Position of perimeter starting points. Options: random, nearest, aligned, rear; default: aligned
    seam_position: Literal["random", "nearest", "aligned", "rear"] | None = None

    # --thick-bridges
    # If enabled, bridges are more reliable but may look worse. Disabled = better-looking bridges, shorter reliable distances.
    thick_bridges: bool = False

    # --thin-walls
    # Detect single-width walls (collapse two-extrusion areas into a single trace).
    thin_walls: bool = False

    # --top-one-perimeter-type
    # Use only one perimeter on flat top surface. Options: none, top, topmost; default: none
    top_one_perimeter_type: Literal["none", "top", "topmost"] | None = None

    # --top-solid-layers N
    # Number of solid layers to generate on top surfaces. (default: 3)
    top_solid_layers: int | None = Field(
        default=None, ge=0, description="Number of solid layers on top surfaces"
    )

    # --top-solid-min-thickness N
    # Minimum thickness of top shell. Top solid layers may increase if needed to prevent pillowing. (mm, default: 0)
    top_solid_min_thickness: float | None = Field(
        default=None, ge=0, description="Minimum thickness of top shell (mm)"
    )

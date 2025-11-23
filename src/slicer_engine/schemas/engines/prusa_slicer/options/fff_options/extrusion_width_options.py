from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["ExtrusionWidthOptions"]


class ExtrusionWidthOptions(BasePrusaSlicerOptions):
    # --automatic-extrusion-widths
    # Automatically calculates extrusion widths based on the nozzle diameter.
    automatic_extrusion_widths: bool = False

    # --external-perimeter-extrusion-width N
    # Manual extrusion width for external perimeters. Zero = use default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    external_perimeter_extrusion_width: float | None = None

    # --extrusion-width N
    # Manual extrusion width for general use. Zero = auto-derived from nozzle diameter. Can be percentage. (mm or %, default: 0)
    extrusion_width: float | None = None

    # --first-layer-extrusion-width N
    # Manual extrusion width for first layer. Zero = default. Can be percentage (default: 200%)
    first_layer_extrusion_width: float | None = None

    # --infill-extrusion-width N
    # Manual extrusion width for infill. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    infill_extrusion_width: float | None = None

    # --perimeter-extrusion-width N
    # Manual extrusion width for perimeters. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    perimeter_extrusion_width: float | None = None

    # --solid-infill-extrusion-width N
    # Manual extrusion width for solid infill. Zero = default (1.125 x nozzle diameter). Can be percentage. (mm or %, default: 0)
    solid_infill_extrusion_width: float | None = None

    # --support-material-extrusion-width N
    # Manual extrusion width for support material. Zero = default (nozzle diameter). Can be percentage. (mm or %, default: 0)
    support_material_extrusion_width: float | None = None

    # --top-infill-extrusion-width N
    # Manual extrusion width for top infill. Zero = default (nozzle diameter). Can be percentage. (mm or %, default: 0)
    top_infill_extrusion_width: float | None = None

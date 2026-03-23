from typing import Any, Literal

from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["InfillOptions"]


class InfillOptions(BasePrusaSlicerOptions):
    def _convert_option_value_by_type(
        self, field_name: str, value: Any
    ) -> list[str]:
        if field_name == "fill_density" and isinstance(value, int):
            return [f"--{self._convert_field_name_to_cli(field_name)}={value}%"]
        return super()._convert_option_value_by_type(field_name, value)

    # --automatic-infill-combination
    # Automatically combines infill of several layers to speed up print while preserving thin perimeters.
    automatic_infill_combination: bool = False

    # --automatic-infill-combination-max-layer-height N
    # Maximum layer height for combining infill when automatic infill combining is enabled.
    # Can be absolute in mm or percentage of nozzle diameter. (default: 100%)
    automatic_infill_combination_max_layer_height: float | None = None

    # --bottom-fill-pattern
    # Fill pattern for bottom infill (only affects bottom external visible layer).
    # Options: rectilinear, monotonic, monotoniclines, alignedrectilinear, concentric, hilbertcurve, archimedeanchords, octagramspiral
    # Default: monotonic
    bottom_fill_pattern: (
        Literal[
            "rectilinear",
            "monotonic",
            "monotoniclines",
            "alignedrectilinear",
            "concentric",
            "hilbertcurve",
            "archimedeanchords",
            "octagramspiral",
        ]
        | None
    ) = None

    # --bridge-angle N
    # Bridging angle override. 0 = automatic calculation, 180° = zero angle. (°, default: 0)
    bridge_angle: float | None = Field(
        default=None, ge=0, le=180, description="Bridging angle override (°)"
    )

    # --fill-angle N
    # Default base angle for infill orientation. (°, default: 45)
    fill_angle: float | None = Field(
        default=None, ge=0, le=360, description="Infill angle (°)"
    )

    # --fill-density
    # Density of internal infill, 0% - 100%. (%, default: 20)
    fill_density: int | None = Field(
        default=None, ge=0, le=100, description="Infill density (%)"
    )

    # --fill-pattern
    # Fill pattern for general low-density infill.
    # Options: rectilinear, alignedrectilinear, grid, triangles, stars, cubic, line, concentric, honeycomb, 3dhoneycomb,
    # gyroid, hilbertcurve, archimedeanchords, octagramspiral, adaptivecubic, supportcubic, lightning, zigzag
    # Default: stars
    fill_pattern: (
        Literal[
            "rectilinear",
            "alignedrectilinear",
            "grid",
            "triangles",
            "stars",
            "cubic",
            "line",
            "concentric",
            "honeycomb",
            "3dhoneycomb",
            "gyroid",
            "hilbertcurve",
            "archimedeanchords",
            "octagramspiral",
            "adaptivecubic",
            "supportcubic",
            "lightning",
            "zigzag",
        ]
        | None
    ) = None

    # --infill-every-layers N
    # Combine infill and speed up print by extruding thicker layers while preserving perimeters. (layers, default: 1)
    infill_every_layers: int | None = Field(
        default=None, ge=1, description="Combine infill every N layers"
    )

    # --solid-infill-below-area N
    # Force solid infill for regions smaller than this area. (mm², default: 70)
    solid_infill_below_area: float | None = Field(
        default=None,
        ge=0,
        description="Force solid infill below this area (mm²)",
    )

    # --solid-infill-every-layers N
    # Force solid layer every given number of layers. Zero = disable. (layers, default: 0)
    solid_infill_every_layers: int | None = Field(
        default=None,
        ge=0,
        description="Force solid layer every N layers (0 = disabled)",
    )

    # --top-fill-pattern
    # Fill pattern for top infill (only affects top visible layer).
    # Options same as bottom-fill-pattern. Default: monotonic
    top_fill_pattern: (
        Literal[
            "rectilinear",
            "monotonic",
            "monotoniclines",
            "alignedrectilinear",
            "concentric",
            "hilbertcurve",
            "archimedeanchords",
            "octagramspiral",
        ]
        | None
    ) = None

    # Acceleration for infill (mm/s², default: 0). 0 = disabled.
    infill_acceleration: float | None = Field(
        default=None,
        ge=0,
        description="Infill acceleration (mm/s², 0 = disabled)",
    )

    # Print infill before perimeters
    infill_first: bool = False

    # --top-solid-infill-acceleration N
    # Acceleration used for top solid infill. Zero = use solid infill value. (mm/s², default: 0)
    top_solid_infill_acceleration: float | None = Field(
        default=None,
        ge=0,
        description="Top solid infill acceleration (mm/s², 0 = use solid infill value)",
    )

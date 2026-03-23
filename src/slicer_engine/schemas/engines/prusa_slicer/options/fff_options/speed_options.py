from pydantic import Field

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["SpeedOptions"]


class SpeedOptions(BasePrusaSlicerOptions):
    # --bridge-speed N
    # Speed for printing bridges. (mm/s, default: 60)
    bridge_speed: float | None = Field(
        default=None, ge=0, description="Bridge printing speed (mm/s)"
    )

    # --enable-dynamic-overhang-speeds
    # Enables dynamic speed control on overhangs.
    enable_dynamic_overhang_speeds: bool = False

    # --external-perimeter-speed N
    # Speed of external perimeters (visible ones). Can be percentage of perimeters speed. Zero = auto. (mm/s or %, default: 50)
    external_perimeter_speed: float | None = Field(
        default=None,
        ge=0,
        description="External perimeter speed (mm/s or %, 0 = auto)",
    )

    # --gap-fill-speed N
    # Speed for filling small gaps using short zigzag moves. Keep low to reduce shaking/resonance. Zero = disable. (mm/s, default: 20)
    gap_fill_speed: float | None = Field(
        default=None, ge=0, description="Gap fill speed (mm/s, 0 = disable)"
    )

    # --infill-speed N
    # Speed for printing internal fill. Zero = auto. (mm/s, default: 80)
    infill_speed: float | None = Field(
        default=None, ge=0, description="Infill printing speed (mm/s, 0 = auto)"
    )

    # --ironing-speed N
    # Speed for ironing. (mm/s, default: 15)
    ironing_speed: float | None = Field(
        default=None, ge=0, description="Ironing speed (mm/s)"
    )

    # --over-bridge-speed N
    # Speed for printing solid infill above bridges. Zero = use solid infill speed. Percentage = over solid infill speed. (mm/s or %, default: 0)
    over_bridge_speed: float | None = Field(
        default=None,
        ge=0,
        description="Over-bridge solid infill speed (mm/s or %, 0 = use solid infill speed)",
    )

    # --overhang-speed-0 N
    # Speed for overhangs (0 = full overhang, 100 = no overhang). Speeds interpolated linearly. Percentage = over external perimeter speed. (mm/s or %, default: 15)
    overhang_speed_0: float | None = Field(
        default=None,
        ge=0,
        description="Overhang speed at 0% overlap (mm/s or %)",
    )

    # --overhang-speed-1 N
    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 15)
    overhang_speed_1: float | None = Field(
        default=None,
        ge=0,
        description="Overhang speed at 25% overlap (mm/s or %)",
    )

    # --overhang-speed-2 N
    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 20)
    overhang_speed_2: float | None = Field(
        default=None,
        ge=0,
        description="Overhang speed at 50% overlap (mm/s or %)",
    )

    # --overhang-speed-3 N
    # Same as overhang-speed-0 for different overlap threshold. (mm/s or %, default: 25)
    overhang_speed_3: float | None = Field(
        default=None,
        ge=0,
        description="Overhang speed at 75% overlap (mm/s or %)",
    )

    # --perimeter-speed N
    # Speed for perimeters (contours/vertical shells). Zero = auto. (mm/s, default: 60)
    perimeter_speed: float | None = Field(
        default=None,
        ge=0,
        description="Perimeter printing speed (mm/s, 0 = auto)",
    )

    # --small-perimeter-speed N
    # Speed for small perimeters (radius <= 6.5mm, usually holes). Can be percentage of perimeter speed. Zero = auto. (mm/s or %, default: 15)
    small_perimeter_speed: float | None = Field(
        default=None,
        ge=0,
        description="Small perimeter speed (mm/s or %, 0 = auto)",
    )

    # --solid-infill-speed N
    # Speed for solid regions (top/bottom/internal horizontal shells). Can be percentage of infill speed. Zero = auto. (mm/s or %, default: 20)
    solid_infill_speed: float | None = Field(
        default=None,
        ge=0,
        description="Solid infill speed (mm/s or %, 0 = auto)",
    )

    # --top-solid-infill-speed N
    # Speed for top solid layers (uppermost external layers only). Can be percentage of solid infill speed. Zero = auto. (mm/s or %, default: 15)
    top_solid_infill_speed: float | None = Field(
        default=None,
        ge=0,
        description="Top solid infill speed (mm/s or %, 0 = auto)",
    )

    # --min-print-speed
    # Minimum print speed below which scaling is not applied. (mm/s, default: 10)
    min_print_speed: float | None = Field(
        default=None, ge=0, description="Minimum print speed (mm/s)"
    )

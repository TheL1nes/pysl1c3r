from pydantic import Field

from pysl1c3r.core import BasePrusaSlicerSchema

__all__ = ["TransformOptions"]


class TransformOptions(BasePrusaSlicerSchema):
    params_priority_: int = 4

    # --align-xy X,Y
    align_xy: tuple[float, float] | None = None

    # --center X,Y
    center: tuple[float, float] | None = None

    # --cut N
    cut: float | None = None

    # --dont-arrange
    dont_arrange: bool = False

    # --duplicate N
    duplicate: int | None = None

    # --duplicate-grid X,Y
    duplicate_grid: tuple[int, int] | None = None

    # --ensure-on-bed (default True, disable with --no-ensure-on-bed)
    ensure_on_bed: bool | None = None

    # --merge / -m
    merge: bool = False

    # --rotate N (Z axis)
    rotate: float | None = None

    # --rotate-x N
    rotate_x: float | None = None

    # --rotate-y N
    rotate_y: float | None = None

    # --scale N (scalar or percentage)
    scale: float | None = Field(default=None, gt=0, allow_inf_nan=False)

    # --scale-to-fit X,Y,Z
    scale_to_fit: tuple[float, float, float] | None = None

    # --split
    split: bool = False

from typing import Literal

from pydantic import Field, FiniteFloat

from pysl1c3r.core import BaseOrcaSlicerSchema

__all__ = ["TransformOptions"]


class TransformOptions(BaseOrcaSlicerSchema):
    params_priority_: int = 1

    center: tuple[FiniteFloat, FiniteFloat] | None = None

    arrange: Literal[0, 1] = Field(
        default=0,
        description="Arrange option: disable, enable, or auto.",
    )

    assemble: bool = Field(
        default=False,
        description=(
            "Arrange supplied models on a plate and merge them into a single model "
            "to perform actions once."
        ),
    )

    ensure_on_bed: bool = Field(
        default=True,
        description="Lift the object above the bed if it is partially below.",
    )

    orient: Literal[0, 1] = Field(
        default=0,
        description="Orientation option: disable, enable, or auto.",
    )

    repetitions: int | None = Field(
        default=None,
        ge=1,
        description="Number of repetitions of the whole model.",
    )

    rotate: float | None = Field(
        default=None, description="Rotation angle around the Z axis in degrees."
    )

    rotate_x: float | None = Field(
        default=None, description="Rotation angle around the X axis in degrees."
    )

    rotate_y: float | None = Field(
        default=None, description="Rotation angle around the Y axis in degrees."
    )

    scale: float | None = Field(
        default=None, description="Scale factor applied to the model."
    )

    clone_objects: list[int] | None = Field(
        default=None,
        min_length=1,
        description='Clone objects in the load list, e.g. "1,3,1,10".',
    )

    convert_unit: bool = Field(
        default=False, description="Convert the units of the model."
    )

    skip_objects: list[int] | None = Field(
        default=None,
        min_length=1,
        description='Skip specified objects during printing, e.g. "3,5,10,77".',
    )

    allow_rotations: bool = Field(
        default=False,
        description="If enabled, Arrange will allow rotation when placing objects.",
    )

    allow_multicolor_oneplate: bool = Field(
        default=False,
        description="If enabled, Arrange will allow multiple colors on one plate.",
    )

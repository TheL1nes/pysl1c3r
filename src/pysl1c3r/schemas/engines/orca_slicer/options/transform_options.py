from typing import Literal

from pydantic import Field, field_validator

from pysl1c3r.core import BaseOrcaSlicerSchema

__all__ = ["TransformOptions"]


class TransformOptions(BaseOrcaSlicerSchema):
    params_priority_: int = 1

    arrange: Literal[0, 1] = Field(
        default=0,
        description="Arrange option: 0 disables, 1 enables.",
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
        description="Orientation option: 0 disables, 1 enables.",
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
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="Scale factor applied to the model.",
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

    @field_validator("assemble", "convert_unit", "allow_multicolor_oneplate")
    @classmethod
    def validate_disabled(cls, value: bool) -> bool:
        if value:
            raise ValueError(
                "This transform is not supported by Orca. Use orient, arrange, rotate or scale."
            )
        return value

    @field_validator("repetitions", "clone_objects", "skip_objects")
    @classmethod
    def validate_unset(cls, value: int | list[int] | None) -> None:
        if value is not None:
            raise ValueError(
                "This transform is not supported by Orca. Select input objects before slicing."
            )

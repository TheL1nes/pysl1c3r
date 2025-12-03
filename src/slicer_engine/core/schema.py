import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, model_validator

from slicer_engine.core.consts import PRUSA_SLICER_NONE

__all__ = [
    "BasePrusaSlicerOptions",
    "BasePrusaSlicerSchema",
    "BaseSliceSettings",
    "BaseSlicerResult",
    "BaseSlicerSettings",
]


def _base_validate_model_before_init(data: Any):
    if isinstance(data, dict):
        for key, value in data.items():
            if value == PRUSA_SLICER_NONE:
                data[key] = None
    return data


class BasePrusaSlicerSchema(BaseModel):
    params_priority_: int = Field(ge=1, le=4)

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return _base_validate_model_before_init(data)

    def _convert_field_name_to_cli(self, field_name: str) -> str:
        return field_name.replace("_", "-")

    def _convert_option_value_by_type(
        self, field_name: str, value: Any
    ) -> list[str]:
        list_of_args: list[str] = []
        if isinstance(value, str):
            list_of_args.extend(
                [f"--{self._convert_field_name_to_cli(field_name)}", str(value)]
            )
        elif isinstance(value, Path):
            list_of_args.extend(
                [
                    f"--{self._convert_field_name_to_cli(field_name)}",
                    os.path.abspath(value.as_posix()),
                ]
            )
        elif value is True:
            list_of_args.append(
                f"--{self._convert_field_name_to_cli(field_name)}"
            )
        elif isinstance(value, int | float):
            list_of_args.append(
                f"--{self._convert_field_name_to_cli(field_name)}={value}"
            )
        elif value is None:
            return []
        else:
            raise ValueError(
                f"({self.__class__.__name__}): Not supported type ({type(value)}): {value}"
            )
        return list_of_args

    def convert_to_prusa_slicer_cli_args(self) -> list[str]:
        list_of_args: list[str] = []
        for field_name in self.model_fields_set:
            list_of_args.extend(
                self._convert_option_value_by_type(
                    field_name, getattr(self, field_name)
                )
            )
        return list_of_args


class BasePrusaSlicerOptions(BasePrusaSlicerSchema):
    params_priority_: int = 2


class BaseSlicerSettings(BaseModel):
    slicer_path: Path


class BaseSliceSettings(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return _base_validate_model_before_init(data)


class BaseSlicerResult(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data):
        return _base_validate_model_before_init(data)

from pathlib import Path
from typing import Any

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
)

from .mixin import BaseSlicerSchema

__all__ = [
    "BaseOrcaSlicerFilamentOptions",
    "BaseOrcaSlicerOptions",
    "BaseOrcaSlicerProcessOptions",
    "BaseOrcaSlicerSchema",
    "OrcaSlicerFilamentSystemPath",
    "OrcaSlicerMachineModelData",
    "OrcaSlicerMachinePresetData",
    "OrcaSlicerMachineSystemPath",
    "OrcaSlicerProcessSystemPath",
    "OrcaSlicerSystemFileData",
]


class BaseOrcaSlicerSystemPath(BaseModel):
    name: str
    sub_path: Path


class OrcaSlicerMachineSystemPath(BaseOrcaSlicerSystemPath): ...


class OrcaSlicerMachinePresetData(BaseModel):
    printer_model: str = ""
    default_bed_type: str = ""


class OrcaSlicerMachineModelData(BaseModel):
    name: str
    model_id: str = ""


class OrcaSlicerFilamentSystemPath(BaseOrcaSlicerSystemPath): ...


class OrcaSlicerProcessSystemPath(BaseOrcaSlicerSystemPath): ...


class OrcaSlicerSystemFileData(BaseModel):
    name: str
    url: AnyHttpUrl | None = None
    version: str
    force_update: bool
    description: str
    process_list: list[OrcaSlicerProcessSystemPath] = Field(
        default_factory=list
    )
    filament_list: list[OrcaSlicerFilamentSystemPath] = Field(
        default_factory=list
    )
    machine_list: list[OrcaSlicerMachineSystemPath] = Field(
        default_factory=list
    )
    machine_model_list: list[OrcaSlicerMachineSystemPath] = Field(
        default_factory=list
    )

    @computed_field(return_type=dict[str, Path])
    @property
    def map_name_process_path(self):
        return {x.name: x.sub_path for x in self.process_list}

    @computed_field(return_type=dict[str, Path])
    @property
    def map_name_filament_path(self):
        return {x.name: x.sub_path for x in self.filament_list}

    @computed_field(return_type=dict[str, Path])
    @property
    def map_name_machine_path(self):
        return {x.name: x.sub_path for x in self.machine_list}


class BaseOrcaSlicerSchema(BaseSlicerSchema):
    params_priority_: int = Field(ge=1, le=3)

    def _convert_option_value_by_type(
        self, field_name: str, value: Any
    ) -> list[str]:
        if isinstance(value, int | float) and not isinstance(value, bool):
            return [
                f"--{self._convert_field_name_to_cli(field_name)}",
                str(value),
            ]
        elif value and isinstance(value, list):
            if all(isinstance(x, int | float) for x in value):
                return [
                    f"--{self._convert_field_name_to_cli(field_name)}",
                    f"{','.join(map(str, value))}"
                    if len(value) > 1
                    else str(value[0]),
                ]
            elif all(isinstance(x, Path) for x in value):
                return [
                    f"--{self._convert_field_name_to_cli(field_name)}",
                    f"{';'.join(map(lambda x: x.as_posix(), value))}"
                    if len(value) > 1
                    else value[0].as_posix(),
                ]

        return super()._convert_option_value_by_type(field_name, value)


class BaseOrcaSlicerOptions(BaseOrcaSlicerSchema):
    params_priority_: int = 2


class _BaseOrcaSlicerJsonOptions(BaseModel):
    """Shared base for OrcaSlicer JSON option overrides (process and filament).

    Converts Pydantic fields to a flat dict for JSON config merging.
    Only explicitly set fields are included.
    """

    model_config = ConfigDict(extra="forbid")

    def to_dict(self) -> dict[str, Any]:
        """Convert to dict containing only explicitly set fields.

        Returns dict with OrcaSlicer-compatible JSON values (strings for
        numeric values as OrcaSlicer expects them).
        """
        result: dict[str, Any] = {}
        for field_name in self.model_fields_set:
            value = getattr(self, field_name)
            if value is not None:
                result[field_name] = self._convert_value(value)
        return result

    def _convert_value(self, value: Any) -> str | list[Any] | bool:
        """Convert Python values to OrcaSlicer JSON format."""
        if isinstance(value, bool):
            return "1" if value else "0"
        elif isinstance(value, int | float):
            return str(value)
        elif isinstance(value, str):
            return value
        elif isinstance(value, list):
            return [self._convert_value(v) for v in value]
        return value


class BaseOrcaSlicerProcessOptions(_BaseOrcaSlicerJsonOptions):
    """Base class for OrcaSlicer process option overrides.

    Merges into the process JSON config file.
    """


class BaseOrcaSlicerFilamentOptions(_BaseOrcaSlicerJsonOptions):
    """Base class for OrcaSlicer filament option overrides.

    Merges into filament JSON config files.
    """

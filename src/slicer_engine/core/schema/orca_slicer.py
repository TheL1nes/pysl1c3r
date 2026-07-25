from pathlib import Path
from typing import Any, ClassVar

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    model_validator,
)

from slicer_engine.core.consts import ORCA_SLICER_STRUCTURAL_KEYS
from slicer_engine.core.exceptions import (
    InvalidOrcaOptionValueError,
    OrcaSlicerOptionScopeError,
    UnknownOrcaOptionError,
)
from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType

from .engines import BaseSlicerResult
from .mixin import BaseSlicerSchema
from .orca_slicer_config import get_orca_slicer_config

__all__ = [
    "BaseOrcaSlicerFilamentOptions",
    "BaseOrcaSlicerMachineOptions",
    "BaseOrcaSlicerOptions",
    "BaseOrcaSlicerPresetOptions",
    "BaseOrcaSlicerProcessOptions",
    "BaseOrcaSlicerSchema",
    "BaseOrcaSlicerSliceResultSettings",
    "OrcaSlicerFilamentSystemPath",
    "OrcaSlicerMachineSystemPath",
    "OrcaSlicerProcessSystemPath",
    "OrcaSlicerSystemFileData",
]


class BaseOrcaSlicerSystemPath(BaseModel):
    name: str
    sub_path: Path


class OrcaSlicerMachineSystemPath(BaseOrcaSlicerSystemPath): ...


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


class BaseOrcaSlicerPresetOptions(BaseModel):
    """Overrides for exactly one OrcaSlicer preset type.

    Every set field is checked against the generated configuration definition,
    because OrcaSlicer checks none of it: an unknown key is dropped silently
    and an out-of-scope key is simply never read, so both produce a successful
    slice with the default value instead of an error.
    """

    model_config = ConfigDict(extra="forbid")

    preset_type: ClassVar[OrcaSlicerPresetType]

    @model_validator(mode="after")
    def _reject_options_orca_would_ignore(self):
        for key, value in self.to_dict().items():
            self._resolve(key, value)
        return self

    def to_dict(self) -> dict[str, Any]:
        """Explicitly set options, as the Python values that were given."""
        return {
            field_name: getattr(self, field_name)
            for field_name in self.model_fields_set
            if getattr(self, field_name) is not None
        }

    def to_preset_overrides(self) -> dict[str, str | list[str]]:
        """Explicitly set options, as a preset JSON stores them."""
        return dict(
            self._resolve(key, value) for key, value in self.to_dict().items()
        )

    def _resolve(self, key: str, value: Any) -> tuple[str, str | list[str]]:
        option = get_orca_slicer_config().get(key)
        if option is None or key in ORCA_SLICER_STRUCTURAL_KEYS:
            raise UnknownOrcaOptionError(
                "is not an option OrcaSlicer would read; it would be "
                "silently ignored",
                option=key,
            )
        if not option.in_scope(self.preset_type.scopes):
            raise OrcaSlicerOptionScopeError(
                f"belongs to the {', '.join(option.scopes)} scope, so it is "
                f"read from a different preset than {self.preset_type}",
                option=key,
            )
        problems = option.problems_with(value)
        if problems:
            raise InvalidOrcaOptionValueError("; ".join(problems), option=key)
        return option.key, option.serialize(value)

    @property
    def has_overrides(self) -> bool:
        return bool(self.model_fields_set)


class BaseOrcaSlicerProcessOptions(BaseOrcaSlicerPresetOptions):
    """Options stored in the process JSON."""

    preset_type: ClassVar[OrcaSlicerPresetType] = OrcaSlicerPresetType.PROCESS


class BaseOrcaSlicerFilamentOptions(BaseOrcaSlicerPresetOptions):
    """Options stored in a filament JSON."""

    preset_type: ClassVar[OrcaSlicerPresetType] = OrcaSlicerPresetType.FILAMENT


class BaseOrcaSlicerSliceResultSettings(BaseSlicerResult):
    """The effective settings a finished slice reports back.

    The same option set as the override models, read the other way round: out
    of the G-code config block rather than into a preset. Unknown keys are kept
    out of the model but not rejected, since a newer OrcaSlicer emitting an
    extra comment is not a reason to fail a slice that already succeeded.
    """

    model_config = ConfigDict(extra="ignore")

    def to_dict(self) -> dict[str, Any]:
        """The options this slice actually reported, without the unset ones."""
        return {
            field_name: value
            for field_name in self.model_fields_set
            if (value := getattr(self, field_name)) is not None
        }


class BaseOrcaSlicerMachineOptions(BaseOrcaSlicerPresetOptions):
    """Options stored in the machine (printer) JSON.

    Upstream keeps retraction and Z-hop in
    ``PrintConfigDef::extruder_option_keys``, so they are per-extruder vectors
    on the printer preset, not process settings.
    """

    preset_type: ClassVar[OrcaSlicerPresetType] = OrcaSlicerPresetType.MACHINE

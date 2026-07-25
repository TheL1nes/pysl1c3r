from typing import Any, ClassVar

from pydantic import ConfigDict, Field, model_validator

from slicer_engine.core.exceptions.prusa_slicer import (
    InvalidPrusaOptionValueError,
    PrusaOptionTechnologyError,
    UnknownPrusaOptionError,
)
from slicer_engine.core.types.prusa_slicer.technologies import (
    PrusaSlicerTechnology,
)

from .engines import BaseSlicerResult
from .mixin import BaseSlicerSchema
from .prusa_slicer_config import PrusaSlicerOption, get_prusa_slicer_config

__all__ = [
    "BasePrusaSlicerFFFOptions",
    "BasePrusaSlicerOptions",
    "BasePrusaSlicerResultSettings",
    "BasePrusaSlicerSLAOptions",
    "BasePrusaSlicerSchema",
    "BasePrusaSlicerTechnologyOptions",
]


class BasePrusaSlicerSchema(BaseSlicerSchema):
    params_priority_: int = Field(ge=1, le=4)


class BasePrusaSlicerOptions(BasePrusaSlicerSchema):
    params_priority_: int = 2


class BasePrusaSlicerTechnologyOptions(BasePrusaSlicerOptions):
    """Options a caller may set for one printer technology.

    Every set field is checked against the generated configuration definition,
    because PrusaSlicer checks none of it: an unknown key is dropped by
    ``handle_legacy`` and an option of the wrong technology is dropped by
    ``finalize_print_config``, both without a word.
    """

    model_config = ConfigDict(extra="forbid")

    technology: ClassVar[PrusaSlicerTechnology]

    @model_validator(mode="after")
    def _reject_options_prusa_would_ignore(self):
        for key, value in self.to_dict().items():
            self._resolve(key, value)
        return self

    def to_dict(self) -> dict[str, Any]:
        """Explicitly set options, as the Python values that were given."""
        return {
            field_name: getattr(self, field_name)
            for field_name in self.model_fields_set
            if field_name != "params_priority_"
            and getattr(self, field_name) is not None
        }

    def convert_to_cli_args(self) -> list[str]:
        """``--flag value`` pairs, serialised as ``read_cli`` expects them."""
        arguments: list[str] = []
        for key, value in self.to_dict().items():
            option, _ = self._resolve(key, value)
            arguments += option.to_cli_args(value)
        return arguments

    def _resolve(self, key: str, value: Any) -> tuple[PrusaSlicerOption, str]:
        option = get_prusa_slicer_config().get(key)
        if option is None or not option.reachable_from_cli:
            raise UnknownPrusaOptionError(
                "is not an option PrusaSlicer reads from the command line; "
                "it would be silently ignored",
                option=key,
            )
        if not option.in_technology(self.technology):
            raise PrusaOptionTechnologyError(
                f"belongs to {', '.join(option.scopes)}, so a "
                f"{self.technology.name} slice discards it",
                option=key,
            )
        problems = option.problems_with(value)
        if problems:
            raise InvalidPrusaOptionValueError("; ".join(problems), option=key)
        return option, option.to_cli_value(value)

    @property
    def has_overrides(self) -> bool:
        return bool(self.to_dict())


class BasePrusaSlicerFFFOptions(BasePrusaSlicerTechnologyOptions):
    """Options an FFF (filament) slice accepts."""

    technology: ClassVar[PrusaSlicerTechnology] = PrusaSlicerTechnology.FFF


class BasePrusaSlicerSLAOptions(BasePrusaSlicerTechnologyOptions):
    """Options an SLA (resin) slice accepts.

    PrusaSlicer does not validate an SLA configuration at all --
    ``DynamicPrintConfig::validate()`` returns success for ``ptSLA`` -- so these
    bounds are the only check such a value ever gets.
    """

    technology: ClassVar[PrusaSlicerTechnology] = PrusaSlicerTechnology.SLA


class BasePrusaSlicerResultSettings(BaseSlicerResult):
    """The effective settings a finished slice reports back.

    The same option set read the other way round: out of the G-code config
    block for FFF, or ``prusaslicer.ini`` inside the ``.sl1`` for SLA. Unknown
    keys are ignored rather than rejected, since a newer PrusaSlicer emitting
    an extra line is no reason to fail a slice that already produced output.
    """

    model_config = ConfigDict(extra="ignore")

    def to_dict(self) -> dict[str, Any]:
        """The options this slice actually reported, without the unset ones."""
        return {
            field_name: value
            for field_name in self.model_fields_set
            if (value := getattr(self, field_name)) is not None
        }

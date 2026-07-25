"""PrusaSlicer's own configuration definition, generated from its C++ sources.

PrusaSlicer accepts a configuration without saying what it discarded:
``PrintConfigDef::handle_legacy`` ends with ``if (! print_config_def.has(opt_key))
{ opt_key = {}; return; }``, and ``ConfigBase::load`` swallows
``UnknownOptionException`` outright. A misspelled option is dropped and the
slice proceeds with the default.

Two things differ from the OrcaSlicer definition, and both matter:

* Values go to the binary as ``--option value``, so an option is serialised the
  way ``read_cli`` expects rather than the way a preset file stores it.
* There is no ``is_value_valid`` here, so bounds are compared strictly --
  OrcaSlicer's 1e-4 endpoint tolerance has no counterpart.
"""

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from slicer_engine.core.consts.prusa_slicer import PRUSA_CONFIG_DEF_PATH
from slicer_engine.core.consts.prusa_slicer_repo import (
    LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
)
from slicer_engine.core.types.prusa_slicer.technologies import (
    PrusaSlicerTechnology,
)

__all__ = [
    "BUNDLED_PRUSA_VERSION",
    "PrusaSlicerConfigDefinition",
    "PrusaSlicerLegacyRules",
    "PrusaSlicerOption",
    "PrusaSlicerValueKind",
    "get_prusa_slicer_config",
]

#: Definition shipped for the bundled AppImage.
BUNDLED_PRUSA_VERSION = LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX

#: What upstream marks unreachable from the command line.
NOCLI = "ConfigOptionDef::nocli"

PrusaSlicerValueKind = Literal[
    "float",
    "int",
    "bool",
    "string",
    "percent",
    "float_or_percent",
    "enum",
    "point",
    "point3",
    "points_groups",
]


class PrusaSlicerOption(BaseModel):
    """One entry of ``PrintConfigDef::options``."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    key: str
    type: str
    value_kind: PrusaSlicerValueKind
    is_vector: bool
    nullable: bool = False
    scopes: tuple[str, ...] = ()
    label: str | None = None
    full_label: str | None = None
    tooltip: str | None = None
    category: str | None = None
    #: Upstream's ``sidetext``, i.e. the unit shown next to the field.
    sidetext: str | None = None
    mode: str | None = None
    #: ``None`` means upstream left it unset, i.e. unbounded -- not zero.
    min: float | None = None
    max: float | None = None
    max_literal: float | None = None
    ratio_over: str | None = None
    cli: str | None = None
    enum_class: str | None = None
    enum_values: tuple[str, ...] = ()
    enum_keys: tuple[str, ...] = ()
    #: True when the values are GUI suggestions, not a closed set.
    open_ended_values: bool = False
    default: Any = None
    default_raw: str | None = None
    derived_from: str | None = None
    owner: str | None = None
    source_line: int | None = None

    @property
    def allowed_values(self) -> tuple[str, ...]:
        """Accepted values, or empty when the option is not a closed enum."""
        if self.open_ended_values:
            return ()
        return self.enum_values or self.enum_keys

    @property
    def cli_flag(self) -> str:
        """The ``--flag`` this option is passed as.

        ``ConfigOptionDef::cli_args`` defaults to the key with underscores
        replaced; a few options override it with an explicit alias list, of
        which the first is what we use.
        """
        if self.cli and self.cli != NOCLI:
            return f"--{self.cli.split('|')[0]}"
        return f"--{self.key.replace('_', '-')}"

    @property
    def reachable_from_cli(self) -> bool:
        return self.cli != NOCLI

    def in_technology(self, technology: PrusaSlicerTechnology) -> bool:
        return technology in self.scopes

    def problems_with(self, value: Any) -> list[str]:
        """Why PrusaSlicer would reject ``value``; empty when it accepts it."""
        if not self.is_vector:
            return self._problems_with_item(value)
        items = value if isinstance(value, list | tuple) else [value]
        if not items:
            return ["expected at least one value"]
        return [
            f"[{index}] {problem}"
            for index, item in enumerate(items)
            for problem in self._problems_with_item(item)
        ]

    def to_cli_value(self, value: Any) -> str:
        """Render ``value`` as ``read_cli`` deserialises it.

        Vectors are comma-joined exactly as in an ini; a scalar string is taken
        verbatim, since ``Setup.cpp`` leaves unescaping "to the calling shell".
        """
        if not self.is_vector:
            return self._serialize_item(value)
        items = value if isinstance(value, list | tuple) else [value]
        separator = ";" if self.value_kind == "string" else ","
        return separator.join(self._serialize_item(item) for item in items)

    def to_cli_args(self, value: Any) -> list[str]:
        """The argv tokens that set this option.

        A scalar ``coBool`` must carry its value attached with ``=``: upstream
        only consumes a following token for non-boolean options
        (``CLI/Setup.cpp``), so ``--flag 0`` would set the flag *true* and
        leave ``0`` behind to be read as an input file.
        """
        rendered = self.to_cli_value(value)
        if self.value_kind == "bool" and not self.is_vector:
            return [f"{self.cli_flag}={rendered}"]
        return [self.cli_flag, rendered]

    def _problems_with_item(self, value: Any) -> list[str]:
        if value is None:
            return [] if self.nullable else ["value is required"]
        match self.value_kind:
            case "enum":
                allowed = self.allowed_values
                if not allowed or str(value) in allowed:
                    return []
                return [f"{value!r} is not one of {', '.join(allowed)}"]
            case "bool":
                if isinstance(value, bool) or value in {0, 1, "0", "1"}:
                    return []
                return [f"{value!r} is not a boolean"]
            case "string" | "points_groups":
                if isinstance(value, str):
                    return []
                return [f"{value!r} is not a string"]
            case "point" | "point3":
                size = 2 if self.value_kind == "point" else 3
                if isinstance(value, list | tuple) and len(value) == size:
                    return []
                return [f"{value!r} is not a {size}-component point"]
            case _:
                return self._problems_with_number(value)

    def _problems_with_number(self, value: Any) -> list[str]:
        """Mirror the range sweep at the end of ``Slic3r::validate``.

        Strictly, with no tolerance: unlike OrcaSlicer, PrusaSlicer has no
        ``ConfigOptionDef::is_value_valid``, it compares ``v < min || v > max``.
        """
        takes_percent = self.value_kind in {"percent", "float_or_percent"}
        if takes_percent and isinstance(value, str):
            if not value.strip().endswith("%"):
                over = self.ratio_over or "the base value"
                return [
                    f"{value!r} must be a number or a percentage over {over}"
                ]
            value = value.strip().removesuffix("%")

        if isinstance(value, bool):
            return [f"{value!r} is not a number"]
        try:
            number = float(value)
        except (TypeError, ValueError):
            return [f"{value!r} is not a number"]
        if self.value_kind == "int" and not number.is_integer():
            return [f"{value!r} is not an integer"]
        if math.isnan(number):
            return [] if self.nullable else ["nil needs a nullable option"]
        if (self.min is not None and number < self.min) or (
            self.max is not None and number > self.max
        ):
            return [f"{number} not in range [{self.min}, {self.max}]"]
        return []

    def _serialize_item(self, value: Any) -> str:
        if value is None:
            return "nil"
        if isinstance(value, bool):
            return "1" if value else "0"
        if self.value_kind == "point" and isinstance(value, list | tuple):
            return "x".join(_number_text(part) for part in value)
        if self.value_kind == "point3" and isinstance(value, list | tuple):
            return ",".join(_number_text(part) for part in value)
        if isinstance(value, int | float):
            text = _number_text(value)
            # ConfigOptionPercent always serialises with its sign.
            return f"{text}%" if self.value_kind == "percent" else text
        return str(value)


def _number_text(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


class PrusaSlicerLegacyRules(BaseModel):
    """Migrations PrusaSlicer applies before deserialising a value."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    renames: dict[str, str] = Field(default_factory=dict)
    value_rewrites: dict[str, dict[str, str]] = Field(default_factory=dict)
    ignored: tuple[str, ...] = ()


class PrusaSlicerConfigDefinition(BaseModel):
    """The whole configuration definition for one PrusaSlicer version."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    version: str
    tag: str
    commit: str
    options: dict[str, PrusaSlicerOption]
    enums: dict[str, dict[str, int]] = Field(default_factory=dict)
    scopes: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    legacy: PrusaSlicerLegacyRules = Field(
        default_factory=PrusaSlicerLegacyRules
    )

    def get(self, key: str) -> PrusaSlicerOption | None:
        return self.options.get(key)

    def resolve_key(self, key: str) -> str | None:
        """The key PrusaSlicer will use, or ``None`` if it discards it."""
        if key in self.legacy.ignored:
            return None
        renamed = self.legacy.renames.get(key, key)
        return renamed if renamed in self.options else None

    def keys_of(self, technology: PrusaSlicerTechnology) -> frozenset[str]:
        """Every option that technology's configuration accepts."""
        return frozenset(
            key
            for key, option in self.options.items()
            if option.in_technology(technology)
        )

    def overridable_keys_of(
        self, technology: PrusaSlicerTechnology
    ) -> frozenset[str]:
        """:meth:`keys_of` minus what cannot be passed on the command line."""
        return frozenset(
            key
            for key in self.keys_of(technology)
            if self.options[key].reachable_from_cli
        )


@lru_cache(maxsize=4)
def get_prusa_slicer_config(
    version: str = BUNDLED_PRUSA_VERSION,
) -> PrusaSlicerConfigDefinition:
    """Load the option definition for ``version``.

    Regenerate with::

        uv run python -m tools.slicer_config_def --slicer prusa --src <path>
    """
    path = Path(PRUSA_CONFIG_DEF_PATH, f"{version}.json")
    if not path.is_file():
        available = sorted(p.stem for p in PRUSA_CONFIG_DEF_PATH.glob("*.json"))
        raise FileNotFoundError(
            f"no PrusaSlicer config definition for {version!r} "
            f"(have: {', '.join(available) or 'none'})"
        )
    return PrusaSlicerConfigDefinition.model_validate(
        json.loads(path.read_text())
    )

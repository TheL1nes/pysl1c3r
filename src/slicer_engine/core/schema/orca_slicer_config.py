"""OrcaSlicer's own configuration definition, generated from its C++ sources.

OrcaSlicer accepts a preset without telling you what it ignored:
``PrintConfigDef::handle_legacy`` ends with
``if (! print_config_def.has(opt_key)) opt_key = "";``, so a misspelled or
misplaced option is dropped and the slice succeeds with the default value.
Everything needed to catch that here -- names, types, ranges, enum values,
scopes, defaults and the legacy migrations -- is extracted from the OrcaSlicer
sources by ``tools/orca_config_def``.
"""

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from slicer_engine.core.consts.orca_slicer import (
    ORCA_CONFIG_DEF_PATH,
    ORCE_SLICER_STRUCTURAL_KEYS,
)
from slicer_engine.core.consts.orca_slicer_repo import (
    LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
)
from slicer_engine.core.types.orca_slicer.presets import (
    OrcaSlicerOptionScope,
    OrcaSlicerPresetType,
)

__all__ = [
    "BUNDLED_ORCA_VERSION",
    "OrcaSlicerConfigDefinition",
    "OrcaSlicerExitStatus",
    "OrcaSlicerLegacyRules",
    "OrcaSlicerOption",
    "OrcaSlicerValueKind",
    "get_orca_slicer_config",
]

#: Definition shipped for the bundled AppImage.
BUNDLED_ORCA_VERSION = LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX.lstrip("v")

#: ``std::pow(0.1, max_precision)`` with upstream's default precision of 4.
BOUND_TOLERANCE = 1e-4

OrcaSlicerValueKind = Literal[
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


class OrcaSlicerOption(BaseModel):
    """One entry of ``PrintConfigDef::options``."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    key: str
    type: str
    value_kind: OrcaSlicerValueKind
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
    enum_class: str | None = None
    #: Values the UI offers; the set ``Slic3r::validate`` enforces.
    enum_values: tuple[str, ...] = ()
    #: Full deserialiser map; a superset of :attr:`enum_values`.
    enum_keys: tuple[str, ...] = ()
    default: Any = None
    default_raw: str | None = None
    derived_from: str | None = None
    owner: str | None = None
    source_line: int | None = None

    @property
    def allowed_values(self) -> tuple[str, ...]:
        return self.enum_values or self.enum_keys

    def in_scope(self, scopes: frozenset[OrcaSlicerOptionScope]) -> bool:
        return bool(scopes.intersection(self.scopes))

    def problems_with(self, value: Any) -> list[str]:
        """Why OrcaSlicer would reject ``value``; empty when it accepts it.

        Vector options take a per-extruder list, or a single value meaning a
        one-element list, matching how the preset JSONs are written.
        """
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

    def serialize(self, value: Any) -> str | list[str]:
        """Render ``value`` the way a preset JSON stores it."""
        if not self.is_vector:
            return self._serialize_item(value)
        items = value if isinstance(value, list | tuple) else [value]
        return [self._serialize_item(item) for item in items]

    def _problems_with_item(self, value: Any) -> list[str]:
        if value is None:
            return [] if self.nullable else ["value is required"]
        match self.value_kind:
            case "enum":
                if str(value) in self.allowed_values:
                    return []
                allowed = ", ".join(self.allowed_values)
                return [f"{value!r} is not one of {allowed}"]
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
        """Mirror ``ConfigOptionDef::is_value_valid``.

        Bounds are inclusive with a 1e-4 tolerance at the endpoints; an option
        whose ``min`` is exactly 0 rejects every negative value; and a
        ``coFloatOrPercent`` is compared as a bare number, so ``"50%"`` is
        checked against the same bounds as ``50``.
        """
        takes_percent = self.value_kind in {"percent", "float_or_percent"}
        if takes_percent and isinstance(value, str):
            if not value.strip().endswith("%"):
                over = self.ratio_over or "the base value"
                return [
                    f"{value!r} must be a number or a percentage over {over}"
                ]
            value = value.strip().removesuffix("%")

        try:
            number = float(value)
        except (TypeError, ValueError):
            return [f"{value!r} is not a number"]
        if isinstance(value, bool):
            return [f"{value!r} is not a number"]
        if self.value_kind == "int" and not number.is_integer():
            return [f"{value!r} is not an integer"]

        if math.isnan(number):
            if self.nullable:
                return []
            return ["nil is only allowed for nullable options"]
        if self.min == 0 and number < 0:
            return [f"{number} is negative but the minimum is 0"]
        below = self.min is not None and number < self.min - BOUND_TOLERANCE
        above = self.max is not None and number > self.max + BOUND_TOLERANCE
        if below or above:
            return [f"{number} not in range [{self.min}, {self.max}]"]
        return []

    def _serialize_item(self, value: Any) -> str:
        if value is None:
            return "nil"
        if isinstance(value, bool):
            return "1" if value else "0"
        if self.value_kind in {"point", "point3"} and isinstance(
            value, list | tuple
        ):
            return "x".join(_number_text(part) for part in value)
        if isinstance(value, int | float):
            if self.value_kind == "percent":
                return f"{_number_text(value)}%"
            return _number_text(value)
        return str(value)


def _number_text(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


class OrcaSlicerLegacyRules(BaseModel):
    """Migrations OrcaSlicer applies before deserialising a config value."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    renames: dict[str, str] = Field(default_factory=dict)
    value_rewrites: dict[str, dict[str, str]] = Field(default_factory=dict)
    ignored: tuple[str, ...] = ()

    def resolve_value(self, key: str, value: str) -> str:
        return self.value_rewrites.get(key, {}).get(value, value)


class OrcaSlicerExitStatus(BaseModel):
    """What the exit status of an OrcaSlicer run means.

    Upstream's ``main()`` returns the negative ``CLI_*`` constants from
    ``libslic3r/Utils.hpp``, but a process status carries only its low byte, so
    callers observe ``256 + code`` -- 156 is ``CLI_SLICING_ERROR``, not a
    warning.
    """

    model_config = ConfigDict(frozen=True)

    status: int
    code: int
    name: str | None = None
    message: str | None = None

    @property
    def is_success(self) -> bool:
        return self.code == 0

    def __str__(self) -> str:
        described = [f"exit status {self.status}"]
        if self.name:
            described.append(f"{self.name} ({self.code})")
        if self.message:
            described.append(self.message)
        return ": ".join(described)


class OrcaSlicerConfigDefinition(BaseModel):
    """The whole configuration definition for one OrcaSlicer version."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    version: str
    tag: str
    commit: str
    options: dict[str, OrcaSlicerOption]
    enums: dict[str, dict[str, int]] = Field(default_factory=dict)
    scopes: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    exit_codes: dict[str, int] = Field(default_factory=dict)
    exit_code_messages: dict[int, str] = Field(default_factory=dict)
    legacy: OrcaSlicerLegacyRules = Field(default_factory=OrcaSlicerLegacyRules)

    def get(self, key: str) -> OrcaSlicerOption | None:
        return self.options.get(key)

    def resolve_key(self, key: str) -> str | None:
        """The key OrcaSlicer will use, or ``None`` if it discards it.

        Reproduces ``handle_legacy`` end to end: obsolete keys are dropped,
        legacy names renamed, and anything unknown discarded silently.
        """
        if key in self.legacy.ignored:
            return None
        renamed = self.legacy.renames.get(key, key)
        return renamed if renamed in self.options else None

    def keys_of(self, preset_type: OrcaSlicerPresetType) -> frozenset[str]:
        """Every option key OrcaSlicer reads from that preset type."""
        return frozenset(
            key
            for key, option in self.options.items()
            if option.in_scope(preset_type.scopes)
        )

    def overridable_keys_of(
        self, preset_type: OrcaSlicerPresetType
    ) -> frozenset[str]:
        """:meth:`keys_of` without the structural preset keys."""
        return self.keys_of(preset_type) - ORCE_SLICER_STRUCTURAL_KEYS

    def exit_status(self, status: int) -> OrcaSlicerExitStatus:
        code = status - 256 if status > 127 else status
        return OrcaSlicerExitStatus(
            status=status,
            code=code,
            name=next(
                (n for n, v in self.exit_codes.items() if v == code), None
            ),
            message=self.exit_code_messages.get(code),
        )


@lru_cache(maxsize=4)
def get_orca_slicer_config(
    version: str = BUNDLED_ORCA_VERSION,
) -> OrcaSlicerConfigDefinition:
    """Load the option definition for ``version``.

    Regenerate with::

        uv run python -m tools.orca_config_def --orca-src <path> --tag v<version>
    """
    path = Path(ORCA_CONFIG_DEF_PATH, f"{version}.json")
    if not path.is_file():
        available = sorted(p.stem for p in ORCA_CONFIG_DEF_PATH.glob("*.json"))
        raise FileNotFoundError(
            f"no OrcaSlicer config definition for {version!r} "
            f"(have: {', '.join(available) or 'none'})"
        )
    return OrcaSlicerConfigDefinition.model_validate(
        json.loads(path.read_text())
    )

"""Generate the Pydantic option models from the registry.

One flat model per preset type, because that is how OrcaSlicer's key space is
actually organised: a preset JSON is a flat map and the upstream ``category``
metadata is absent for roughly a third of the print options, so grouping by it
would be arbitrary.
"""

import keyword
import re
import textwrap
from dataclasses import dataclass

from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType

from .registry import ConfigOption, Registry

__all__ = [
    "GENERATED_MODELS",
    "collect_enum_types",
    "render_enum_types",
    "render_module",
]


@dataclass(frozen=True)
class OverrideModelSpec:
    """Options a caller may override in one preset type."""

    preset_type: OrcaSlicerPresetType
    title: str
    notes: str = ""

    @property
    def module(self) -> str:
        return f"{self.preset_type}_options"

    @property
    def class_name(self) -> str:
        return f"OrcaSlicer{self.preset_type.capitalize()}Options"

    @property
    def base_class(self) -> str:
        return f"BaseOrcaSlicer{self.preset_type.capitalize()}Options"

    @property
    def annotations(self) -> dict[str, str]:
        return _OVERRIDE_ANNOTATION

    def covers(self, option: ConfigOption) -> bool:
        return (
            bool(self.preset_type.scopes.intersection(option.scopes))
            and option.key not in ORCE_SLICER_STRUCTURAL_KEYS
        )


@dataclass(frozen=True)
class ResultModelSpec:
    """Every option OrcaSlicer reports back in the G-code config block.

    ``DoExport`` dumps the effective ``FullPrintConfig``, i.e. the same option
    set the presets are built from -- so this is generated from the registry
    rather than hand-listed, which is what previously left 91 of 540 fields
    carrying a type the sources contradict.
    """

    module: str = "slice_result_settings"
    class_name: str = "OrcaSlicerSliceResultSettings"
    base_class: str = "BaseOrcaSlicerSliceResultSettings"
    title: str = "Effective settings reported back by a slice"
    notes: str = (
        "Values arrive as C++-serialised strings, and every field is optional "
        "so one renamed G-code comment cannot fail a whole slice."
    )

    @property
    def annotations(self) -> dict[str, str]:
        return _RESULT_ANNOTATION

    def covers(self, option: ConfigOption) -> bool:
        return option.owner in _FFF_CONFIG_OWNERS or bool(option.derived_from)


#: ``PrintConfigDef`` sections that make up an FFF ``FullPrintConfig``.
_FFF_CONFIG_OWNERS = frozenset(
    {
        "PrintConfigDef::init_common_params",
        "PrintConfigDef::init_fff_params",
    }
)

type ModelSpec = OverrideModelSpec | ResultModelSpec

GENERATED_MODELS: tuple[ModelSpec, ...] = (
    OverrideModelSpec(
        preset_type=OrcaSlicerPresetType.PROCESS,
        title="Process (print) options",
    ),
    OverrideModelSpec(
        preset_type=OrcaSlicerPresetType.FILAMENT,
        title="Filament options",
        notes=(
            "Every option here is a per-extruder vector upstream, so values "
            "are lists even when a single filament is used."
        ),
    ),
    OverrideModelSpec(
        preset_type=OrcaSlicerPresetType.MACHINE,
        title="Machine (printer) options",
        notes=(
            "Includes the retraction and Z-hop family, which upstream keeps "
            "in PrintConfigDef::extruder_option_keys -- writing those into a "
            "process preset has no effect."
        ),
    ),
    ResultModelSpec(),
)

#: Structural preset keys, excluded from the user-facing override models.
#:
#: ``inherits`` and the compatibility expressions describe how a preset relates
#: to others, and the wrapper resolves the inheritance chain itself before
#: handing OrcaSlicer a flat preset -- overriding them here would corrupt that.
ORCE_SLICER_STRUCTURAL_KEYS: frozenset[str] = frozenset(
    {
        "inherits",
        "inherits_group",
        "compatible_printers",
        "compatible_printers_condition",
        "compatible_prints",
        "compatible_prints_condition",
    }
)

#: What a caller may pass for an option they want to override.
#:
#: Percentages stay a union so ``"20%"`` type-checks at the call site;
#: ``ProcentType`` normalises to ``float``, which is right for reading a slice
#: back but would reject the string form here.
_OVERRIDE_ANNOTATION: dict[str, str] = {
    "float": "float",
    "int": "int",
    "bool": "bool",
    "string": "str",
    "percent": "float | str",
    "float_or_percent": "float | str",
    "point": "FloatTupleType",
    "point3": "tuple[float, float, float]",
    "points_groups": "str",
}

#: What OrcaSlicer writes back into the G-code config block.
#:
#: Everything arrives as a C++-serialised string, so these lean on the
#: ``BeforeValidator`` types: ``StringNoneType`` maps ``"nil"`` to ``None``,
#: ``FloatListType`` splits the comma-joined per-extruder values, and
#: ``ColorType`` parses the ``#RRGGBB`` colour fields.
_RESULT_ANNOTATION: dict[str, str] = {
    **_OVERRIDE_ANNOTATION,
    "string": "StringNoneType",
    "percent": "ProcentType",
    "float_or_percent": "ProcentType",
}

CUSTOM_TYPES = frozenset(
    {
        "ColorType",
        "FloatListType",
        "FloatTupleType",
        "ProcentType",
        "StringNoneType",
    }
)


def _camel(key: str) -> str:
    return "".join(part.title() for part in key.split("_"))


def enum_type_name(stem: str) -> str:
    """``SeamPosition`` -> ``OrcaSlicerSeamPositionType``, without stuttering."""
    suffix = "" if stem.endswith("Type") else "Type"
    return f"OrcaSlicer{stem}{suffix}"


def collect_enum_types(
    registry: Registry,
) -> tuple[dict[str, tuple[str, ...]], dict[str, str]]:
    """Return ``({alias: values}, {option key: alias})``.

    One alias per distinct set of accepted values. Options sharing an enum
    class *and* its value set share an alias named after the class; where a
    class is used with different subsets (``InfillPattern``) each subset gets
    its own alias, named after its first option, so the difference stays
    visible at the call site instead of being silently widened.
    """
    groups: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    for key, option in sorted(registry.options.items()):
        values = tuple(option.enum_values or option.enum_keys)
        if option.value_kind != "enum" or not values or not option.enum_class:
            continue
        groups.setdefault((option.enum_class, values), []).append(key)

    sets_per_class: dict[str, int] = {}
    for enum_class, _ in groups:
        sets_per_class[enum_class] = sets_per_class.get(enum_class, 0) + 1

    aliases: dict[str, tuple[str, ...]] = {}
    by_option: dict[str, str] = {}
    for (enum_class, values), keys in groups.items():
        stem = (
            enum_class if sets_per_class[enum_class] == 1 else _camel(keys[0])
        )
        name = enum_type_name(stem)
        aliases[name] = values
        for key in keys:
            by_option[key] = name
    return aliases, by_option


def _annotation(
    option: ConfigOption, enum_types: dict[str, str], spec: ModelSpec
) -> str:
    if option.is_vector and isinstance(spec, ResultModelSpec):
        return _reported_vector(option)
    element = _element_annotation(option, enum_types, spec)
    if not option.is_vector:
        return element
    return f"list[{_constrained_element(element, option)}]"


def _element_annotation(
    option: ConfigOption, enum_types: dict[str, str], spec: ModelSpec
) -> str:
    if _is_colour(option):
        return "ColorType"
    if option.value_kind == "enum":
        return enum_types.get(option.key, "str")
    return spec.annotations[option.value_kind]


def _is_colour(option: ConfigOption) -> bool:
    return option.value_kind == "string" and option.key.endswith(
        ("_colour", "_color")
    )


def _reported_vector(option: ConfigOption) -> str:
    """How a per-extruder option appears in the G-code config block.

    Every element is comma-joined into one comment, so numeric options split
    cleanly with ``FloatListType``; anything else may itself contain a comma
    and is kept as written rather than corrupted by splitting.
    """
    if option.value_kind in {"float", "int", "percent", "float_or_percent"}:
        return "FloatListType"
    return "StringNoneType"


def _constrained_element(annotation: str, option: ConfigOption) -> str:
    """Attach a vector option's bounds to its elements.

    A per-extruder option is a list, so a bare ``le=`` on the field would be
    compared against the list itself rather than each value in it.
    """
    constraints = _constraints(option)
    if not constraints:
        return annotation
    return f"Annotated[{annotation}, Field({', '.join(constraints)})]"


def _constraints(option: ConfigOption) -> list[str]:
    """Field constraints Pydantic can express directly.

    Only plain numeric kinds get ``ge``/``le``: for percent and
    float-or-percent the bound applies to the numeric part of a union, which is
    checked by the shared registry validator instead.
    """
    if option.value_kind not in {"float", "int"}:
        return []
    parts: list[str] = []
    if option.min is not None:
        parts.append(f"ge={_number(option.min)}")
    if option.max is not None:
        parts.append(f"le={_number(option.max)}")
    return parts


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def _description(option: ConfigOption) -> str:
    """Upstream's own words for the option, plus what it leaves unsaid.

    Kept on the field rather than in a comment so it reaches
    ``model_json_schema()`` and ``help()`` like any other Pydantic metadata.
    """
    described = [option.label or option.full_label or option.key]
    if option.sidetext:
        described.append(f"[{option.sidetext}]")
    if option.tooltip:
        described += ["-", option.tooltip]
    described.append(f"(OrcaSlicer default: {_short(option.default)}")
    if option.ratio_over:
        described.append(f", % of {option.ratio_over}")
    if _percent_bounds(option):
        described.append(f", range {_percent_bounds(option)}")
    described.append(")")

    text = re.sub(r"\s+", " ", " ".join(described)).strip()
    return text.replace(" ,", ",").replace("( ", "(").replace(" )", ")")


def _short(default: object) -> str:
    text = repr(default)
    return text if len(text) <= 60 else text[:57] + "..."


def _percent_bounds(option: ConfigOption) -> str:
    """Bounds a percent field cannot express as ``ge``/``le``.

    A ``coPercent`` accepts ``"20%"``, so its ``min``/``max`` constrain the
    number inside the string; only the registry validator can enforce them.
    """
    unbounded = option.min is None and option.max is None
    if option.value_kind not in {"percent", "float_or_percent"} or unbounded:
        return ""
    return f"[{option.min}, {option.max}]"


def _render_field(
    option: ConfigOption, enum_types: dict[str, str], spec: ModelSpec
) -> str:
    if keyword.iskeyword(option.key):  # pragma: no cover - cheap guard
        raise ValueError(f"option {option.key!r} collides with a keyword")
    annotation = _annotation(option, enum_types, spec)
    arguments = ["default=None"]
    if isinstance(spec, OverrideModelSpec):
        if option.is_vector:
            arguments.append("min_length=1")
        else:
            arguments.extend(_constraints(option))
    arguments.append(f"description={_description(option)!r}")
    return (
        f"    {option.key}: {annotation} | None = Field(\n"
        f"        {',\n        '.join(arguments)},\n"
        f"    )\n"
    )


def render_module(spec: ModelSpec, registry: Registry) -> str:
    """Render one generated module as source text."""
    options = sorted(
        (option for option in registry.options.values() if spec.covers(option)),
        key=lambda option: option.key,
    )
    _, enum_types = collect_enum_types(registry)
    fields = "\n".join(
        _render_field(option, enum_types, spec) for option in options
    )

    header = [
        '"""',
        f"{spec.title} for OrcaSlicer {registry.version}.",
        "",
        "Generated by ``tools/orca_config_def`` from the OrcaSlicer sources at",
        f"``{registry.tag}`` ({registry.commit[:12]}). Do not edit by hand:",
        "run the generator again after changing the pinned version.",
    ]
    if spec.notes:
        header += ["", *textwrap.wrap(spec.notes, width=74)]
    header += ['"""', ""]

    if "Annotated[" in fields:
        header += ["from typing import Annotated", ""]
    header += ["from pydantic import Field", ""]
    header += [
        "from slicer_engine.core import (",
        *(f"    {name}," for name in _imported_names(spec, fields, enum_types)),
        ")",
        "",
        f'__all__ = ["{spec.class_name}"]',
        "",
        "",
        f"class {spec.class_name}({spec.base_class}):",
        f'    """{len(options)} options, straight from the OrcaSlicer sources."""',
        "",
    ]
    return "\n".join(header) + "\n" + fields


def _imported_names(
    spec: ModelSpec, fields: str, enum_types: dict[str, str]
) -> list[str]:
    referenced = {
        name
        for name in {*CUSTOM_TYPES, *enum_types.values()}
        if re.search(rf"\b{name}\b", fields)
    }
    return sorted({spec.base_class, *referenced})


def render_enum_types(registry: Registry) -> str:
    """Render the shared value types for every enum option."""
    aliases, _ = collect_enum_types(registry)

    lines = [
        '"""',
        f"Accepted values of every OrcaSlicer {registry.version} enum option.",
        "",
        "Generated by ``tools/orca_config_def`` from the OrcaSlicer sources at",
        f"``{registry.tag}`` ({registry.commit[:12]}). Do not edit by hand.",
        "",
        "Values come from ``ConfigOptionDef::enum_values``, which is the set",
        "``Slic3r::validate`` accepts -- for some options a strict subset of the",
        "deserialiser's ``enum_keys_map``.",
        '"""',
        "",
        "from typing import Literal",
        "",
        "__all__ = [",
        *(f'    "{name}",' for name in sorted(aliases)),
        "]",
        "",
    ]
    for name in sorted(aliases):
        lines += [
            "",
            f"type {name} = Literal[",
            *(f"    {value!r}," for value in aliases[name]),
            "]",
        ]
    return "\n".join(lines) + "\n"

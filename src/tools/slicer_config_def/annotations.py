"""Python annotations for each kind of value a slicer option can hold.

Two tables because the same option is written and read with different types:
a caller passing ``"20%"`` wants that to type-check, while a value read back
out of a slice has already been normalised by a ``BeforeValidator``.
"""

__all__ = ["CUSTOM_TYPES", "OVERRIDE_ANNOTATION", "RESULT_ANNOTATION"]

#: What a caller may pass for an option they want to override.
#:
#: Percentages stay a union so ``"20%"`` type-checks at the call site;
#: ``ProcentType`` normalises to ``float``, which is right for reading a slice
#: back but would reject the string form here.
OVERRIDE_ANNOTATION: dict[str, str] = {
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

#: What the slicer writes back into its own output.
#:
#: Everything arrives as a C++-serialised string, so these lean on the
#: ``BeforeValidator`` types: ``StringNoneType`` maps ``"nil"`` to ``None``,
#: ``FloatListType`` splits the comma-joined per-extruder values, and
#: ``ColorType`` parses the ``#RRGGBB`` colour fields.
RESULT_ANNOTATION: dict[str, str] = {
    **OVERRIDE_ANNOTATION,
    "string": "StringNoneType",
    "percent": "ProcentType",
    "float_or_percent": "ProcentType",
}

CUSTOM_TYPES = frozenset(
    {
        "ColorType",
        "FloatListType",
        "FloatTupleType",
        "ProcentListType",
        "ProcentType",
        "StringNoneType",
    }
)

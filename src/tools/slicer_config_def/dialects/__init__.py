"""Per-slicer extraction dialects."""

from .base import (
    Dialect,
    DialectContext,
    EnumReading,
    ModelSpec,
    OptionEnumReader,
)
from .orca import ORCA
from .prusa import PRUSA

#: Every slicer this tool can extract, keyed by its ``--slicer`` value.
DIALECTS: dict[str, Dialect] = {"orca": ORCA, "prusa": PRUSA}

__all__ = [
    "DIALECTS",
    "ORCA",
    "PRUSA",
    "Dialect",
    "DialectContext",
    "EnumReading",
    "ModelSpec",
    "OptionEnumReader",
]

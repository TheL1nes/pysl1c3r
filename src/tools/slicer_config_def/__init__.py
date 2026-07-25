"""Generate a slicer's option registry and models from its C++ sources.

Developer tooling; not part of the shipped ``slicer_engine`` package.
"""

from .dialects import DIALECTS, Dialect
from .registry import ConfigOption, Registry

__all__ = ["DIALECTS", "ConfigOption", "Dialect", "Registry"]

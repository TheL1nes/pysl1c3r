"""Generate the OrcaSlicer option registry and models from the C++ sources.

Developer tooling; not part of the shipped ``slicer_engine`` package.
"""

from .registry import ConfigOption, Registry

__all__ = ["ConfigOption", "Registry"]

from slicer_engine.core.types.core import ConstType

__all__ = [
    "ENV_ORCA_SLICER_PATH",
    "ENV_ORCA_SLICER_PATH_LEGACY",
    "ENV_PRUSA_SLICER_PATH",
    "ENV_PRUSA_SLICER_PATH_LEGACY",
    "ENV_SLICER_ENGINE_CACHE_DIR",
    "SLICER_ENGINE_CACHE_DIRNAME",
]

# Namespaced names are the documented ones. The bare names are kept as a
# lower-priority fallback: they are what the test suite has always used, and
# they are what a user reaches for first — but they are generic enough that
# another tool could plausibly set them, hence the lower priority.
ENV_PRUSA_SLICER_PATH: ConstType[str] = "SLICER_ENGINE_PRUSA_SLICER_PATH"
ENV_PRUSA_SLICER_PATH_LEGACY: ConstType[str] = "PRUSA_SLICER_PATH"
ENV_ORCA_SLICER_PATH: ConstType[str] = "SLICER_ENGINE_ORCA_SLICER_PATH"
ENV_ORCA_SLICER_PATH_LEGACY: ConstType[str] = "ORCA_SLICER_PATH"

ENV_SLICER_ENGINE_CACHE_DIR: ConstType[str] = "SLICER_ENGINE_CACHE_DIR"

SLICER_ENGINE_CACHE_DIRNAME: ConstType[str] = "slicer-engine"

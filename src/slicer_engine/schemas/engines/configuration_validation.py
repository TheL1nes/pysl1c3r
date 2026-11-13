from typing import Literal

from slicer_engine.core import BaseSlicerResult

__all__ = ["ConfigurationValidation"]


class ConfigurationValidation(BaseSlicerResult):
    valid: bool
    error: str | None = None
    skipped: tuple[Literal["model", "profile_compatibility"], ...] = (
        "model",
        "profile_compatibility",
    )

from typing import Literal

from slicer_engine.core import BaseSlicerResult

__all__ = ["ConfigurationError", "ConfigurationValidation"]


class ConfigurationError(BaseSlicerResult):
    setting: str | None = None
    message: str


class ConfigurationValidation(BaseSlicerResult):
    valid: bool
    errors: list[ConfigurationError]
    skipped: tuple[
        Literal["model", "profile_compatibility", "profile_vendor"], ...
    ] = (
        "model",
        "profile_compatibility",
    )

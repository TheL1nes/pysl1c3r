from typing import Literal

from pysl1c3r.core import BaseSlicerResult

__all__ = [
    "ConfigurationError",
    "ConfigurationSkippedCheck",
    "ConfigurationValidation",
]

type ConfigurationSkippedCheck = Literal[
    "model",
    "geometry",
    "profile_compatibility",
    "profile_vendor",
    "supports",
    "max_print_height",
    "layer_count",
]


class ConfigurationError(BaseSlicerResult):
    setting: str | None = None
    message: str


class ConfigurationValidation(BaseSlicerResult):
    valid: bool
    errors: list[ConfigurationError]
    skipped: tuple[ConfigurationSkippedCheck, ...] = (
        "model",
        "profile_compatibility",
    )

from enum import StrEnum

from slicer_engine.core import BaseSlicerResult

__all__ = ["ConfigurationCheck", "ConfigurationValidation"]


class ConfigurationCheck(StrEnum):
    GEOMETRY = "geometry"
    BUILD_VOLUME = "build_volume"
    HEIGHT = "height"
    PRINT_CONFIGURATION = "print_configuration"
    PROFILE_COMPATIBILITY = "profile_compatibility"
    SUPPORTS = "supports"
    VENDOR_METADATA = "vendor_metadata"


class ConfigurationValidation(BaseSlicerResult):
    fits: bool
    model_checked: bool
    print_checked: bool
    errors: list[str]
    skipped: list[ConfigurationCheck]

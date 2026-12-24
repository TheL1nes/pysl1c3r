from __future__ import annotations

from enum import StrEnum

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.schemas.engines.bindings import (
    ConfigurationValidation as NativeConfigurationValidation,
)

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
    """Configuration checks, errors and checks the backend did not perform."""

    fits: bool
    model_checked: bool
    print_checked: bool
    errors: list[str]
    skipped: list[ConfigurationCheck]

    @classmethod
    def from_native(
        cls,
        result: NativeConfigurationValidation,
        profile_checked: bool,
        profile_errors: list[str],
    ) -> ConfigurationValidation:
        skipped = [ConfigurationCheck.GEOMETRY]
        if not result.model_checked:
            skipped.append(ConfigurationCheck.BUILD_VOLUME)
        if not result.print_checked:
            skipped.append(ConfigurationCheck.PRINT_CONFIGURATION)
        if not profile_checked:
            skipped.append(ConfigurationCheck.PROFILE_COMPATIBILITY)
        skipped.extend(
            [ConfigurationCheck.SUPPORTS, ConfigurationCheck.VENDOR_METADATA]
        )
        return cls(
            fits=result.fits,
            model_checked=result.model_checked,
            print_checked=result.print_checked,
            errors=[*profile_errors, *filter(None, [result.error])],
            skipped=skipped,
        )

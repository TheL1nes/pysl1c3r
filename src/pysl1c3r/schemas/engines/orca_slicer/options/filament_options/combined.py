from typing import Any

from pydantic import BaseModel

from .cooling_fan_options import CoolingFanOptions
from .exhaust_fan_options import ExhaustFanOptions
from .filament_flow_options import FilamentFlowOptions
from .filament_properties_options import FilamentPropertiesOptions
from .filament_retraction_options import FilamentRetractionOptions
from .temperature_options import TemperatureOptions

__all__ = ["OrcaSlicerFilamentOptions"]


class OrcaSlicerFilamentOptions(
    BaseModel, extra="forbid", validate_assignment=True, validate_default=True
):
    """Combined filament options for OrcaSlicer.

    Aggregates all filament option categories and provides a single to_dict()
    method that merges all set options into a dict for JSON config merging.
    """

    cooling_fan: CoolingFanOptions | None = None
    exhaust_fan: ExhaustFanOptions | None = None
    temperature: TemperatureOptions | None = None
    filament_flow: FilamentFlowOptions | None = None
    filament_retraction: FilamentRetractionOptions | None = None
    filament_properties: FilamentPropertiesOptions | None = None

    def to_dict(self) -> dict[str, Any]:
        """Merge all option categories into a single dict.

        Later categories override earlier ones if there are conflicts.
        Only fields that were explicitly set are included.
        """
        result: dict[str, Any] = {}

        option_fields = [
            self.cooling_fan,
            self.exhaust_fan,
            self.temperature,
            self.filament_flow,
            self.filament_retraction,
            self.filament_properties,
        ]

        for options in option_fields:
            if options is not None:
                result.update(options.to_dict())

        return result

    @property
    def has_overrides(self) -> bool:
        """Check if any options have been set."""
        return bool(self.to_dict())

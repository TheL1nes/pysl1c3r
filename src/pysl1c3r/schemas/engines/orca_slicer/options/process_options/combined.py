from typing import Any

from pydantic import BaseModel, model_validator

from .acceleration_options import AccelerationOptions
from .advanced_options import AdvancedOptions
from .extrusion_width_options import ExtrusionWidthOptions
from .fuzzy_skin_options import FuzzySkinOptions
from .infill_options import InfillOptions
from .ironing_options import IroningOptions
from .layers_and_perimeters_options import LayersAndPerimetersOptions
from .retraction_options import RetractionOptions
from .skirt_brim_raft_options import SkirtBrimRaftOptions
from .speed_options import SpeedOptions
from .support_options import SupportOptions

__all__ = ["OrcaSlicerProcessOptions"]


class OrcaSlicerProcessOptions(
    BaseModel, extra="forbid", validate_assignment=True, validate_default=True
):
    """Combined process options for OrcaSlicer.

    Aggregates all option categories and provides a single to_dict() method
    that merges all set options into a dict for JSON config merging.
    """

    speed: SpeedOptions | None = None
    infill: InfillOptions | None = None
    layers_and_perimeters: LayersAndPerimetersOptions | None = None
    support: SupportOptions | None = None
    extrusion_width: ExtrusionWidthOptions | None = None
    acceleration: AccelerationOptions | None = None
    retraction: RetractionOptions | None = None
    skirt_brim_raft: SkirtBrimRaftOptions | None = None
    ironing: IroningOptions | None = None
    advanced: AdvancedOptions | None = None
    fuzzy_skin: FuzzySkinOptions | None = None

    @model_validator(mode="before")
    @classmethod
    def check_support_group(cls, data):
        if isinstance(data, dict):
            for name in SupportOptions.model_fields:
                if name in data:
                    raise ValueError(
                        f"Use process_options.support.{name} instead of process_options.{name}"
                    )
        return data

    def to_dict(self) -> dict[str, Any]:
        """Merge all option categories into a single dict.

        Later categories override earlier ones if there are conflicts.
        Only fields that were explicitly set are included.
        """
        result: dict[str, Any] = {}

        option_fields = [
            self.speed,
            self.infill,
            self.layers_and_perimeters,
            self.support,
            self.extrusion_width,
            self.acceleration,
            self.retraction,
            self.skirt_brim_raft,
            self.ironing,
            self.advanced,
            self.fuzzy_skin,
        ]

        for options in option_fields:
            if options is not None:
                result.update(options.to_dict())

        return result

    @property
    def has_overrides(self) -> bool:
        """Check if any options have been set."""
        return bool(self.to_dict())

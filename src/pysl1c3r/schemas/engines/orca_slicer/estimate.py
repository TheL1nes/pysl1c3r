from typing import ClassVar, Literal

from pydantic import ConfigDict, Field

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.schemas.engines.estimate import PrintEstimate
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.project_3mf import Project3MFPlate, SliceWarning
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = [
    "OrcaComparison",
    "OrcaConfiguration",
    "OrcaFilamentUsage",
    "OrcaPrintEstimate",
    "OrcaSliceResult",
]


class OrcaFilamentUsage(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        from_attributes=True, allow_inf_nan=False
    )

    filament_slot: int = Field(ge=1)
    material_g: float = Field(ge=0)
    material_ml: float = Field(ge=0)
    model_material_g: float = Field(ge=0)
    model_material_ml: float = Field(ge=0)
    support_material_g: float = Field(ge=0)
    support_material_ml: float = Field(ge=0)
    purge_material_g: float | None = Field(default=None, ge=0)
    purge_material_ml: float | None = Field(default=None, ge=0)


class OrcaPrintEstimate(PrintEstimate):
    plate: Project3MFPlate | None = None
    filaments: list[OrcaFilamentUsage]
    warnings: list[SliceWarning] = Field(default_factory=list)


class OrcaSliceResult(SliceResult[PrintOptions, OrcaPrintEstimate]):
    warnings: list[SliceWarning] = Field(default_factory=list)


class OrcaConfiguration(BaseSlicerResult):
    estimate: OrcaPrintEstimate
    effective: PrintOptions
    requested: PrintOptions
    sources: dict[str, Literal["instance", "operation", "profile"]]
    overridden: list[str]
    conflicts: list[str]

    def compare(self, other: "OrcaConfiguration") -> "OrcaComparison":
        previous = self.effective.model_dump(exclude_unset=True)
        current = other.effective.model_dump(exclude_unset=True)
        return OrcaComparison(
            baseline=self,
            variant=other,
            changed=sorted(
                key
                for key in previous.keys() | current.keys()
                if previous.get(key) != current.get(key)
            ),
            time_delta_s=other.estimate.estimated_print_time
            - self.estimate.estimated_print_time,
            material_delta_g=other.estimate.material_g
            - self.estimate.material_g,
        )


class OrcaComparison(BaseSlicerResult):
    baseline: OrcaConfiguration
    variant: OrcaConfiguration
    changed: list[str]
    time_delta_s: float
    material_delta_g: float

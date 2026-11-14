from typing import Self

from pydantic import ConfigDict, Field

from pysl1c3r.core import BaseSlicerResult
from pysl1c3r.schemas.engines.estimate import PrintEstimate
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.output import Result
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = [
    "OrcaEstimateResult",
    "OrcaFilamentUsage",
    "OrcaPrintEstimate",
    "OrcaSliceResult",
]


class OrcaFilamentUsage(BaseSlicerResult):
    model_config = ConfigDict(from_attributes=True, allow_inf_nan=False)

    extruder: int = Field(ge=0, description="Zero-based filament slot.")
    material_g: float = Field(ge=0)
    material_ml: float = Field(ge=0)
    model_material_g: float = Field(ge=0)
    model_material_ml: float = Field(ge=0)
    support_material_g: float = Field(ge=0)
    support_material_ml: float = Field(ge=0)
    flush_material_g: float = Field(ge=0)
    flush_material_ml: float = Field(ge=0)
    wipe_tower_material_g: float = Field(ge=0)
    wipe_tower_material_ml: float = Field(ge=0)


class OrcaPrintEstimate(PrintEstimate):
    filaments: list[OrcaFilamentUsage] = Field(default_factory=list)


class OrcaEstimateResult(OrcaPrintEstimate):
    settings: PrintOptions
    calculation_time: float = Field(
        ge=0, description="Calculation time in seconds."
    )

    @classmethod
    def from_result(cls, result: Result) -> Self:
        return cls(
            **result.estimate.model_dump(),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )


class OrcaSliceResult(SliceResult[PrintOptions, OrcaPrintEstimate]):
    pass

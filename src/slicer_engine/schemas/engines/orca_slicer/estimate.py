from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["OrcaFilamentUsage", "OrcaPrintEstimate", "OrcaSliceResult"]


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


class OrcaSliceResult(SliceResult[PrintOptions, OrcaPrintEstimate]):
    pass

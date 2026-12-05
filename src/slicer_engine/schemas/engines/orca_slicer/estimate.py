from pydantic import ConfigDict, Field

from slicer_engine.core import BaseSlicerResult
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.schemas.engines.project_3mf import Project3MFPlate
from slicer_engine.schemas.engines.slice_result import SliceResult

__all__ = ["OrcaFilamentUsage", "OrcaPrintEstimate", "OrcaSliceResult"]


class OrcaFilamentUsage(BaseSlicerResult):
    model_config = ConfigDict(from_attributes=True, allow_inf_nan=False)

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


class OrcaSliceResult(SliceResult[PrintOptions, OrcaPrintEstimate]):
    pass

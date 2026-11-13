from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, FilePath

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "BuildPlateInspection",
    "GeometryCheck",
    "GeometryCounts",
    "GeometryFinding",
    "GeometryInspection",
    "GeometryRepairResult",
    "GeometrySeverity",
]


class GeometryCheck(StrEnum):
    DEGENERATE_TRIANGLES = "degenerate-triangles"
    BOUNDARY_EDGES = "boundary-edges"
    NON_MANIFOLD_EDGES = "non-manifold-edges"
    INCONSISTENT_WINDING = "inconsistent-winding"
    DISCONNECTED_COMPONENTS = "disconnected-components"
    OUTWARD_ORIENTATION = "outward-orientation"
    SELF_INTERSECTIONS = "self-intersections"


class GeometrySeverity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class BuildPlateInspection(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    model_width_mm: float = Field(ge=0)
    model_depth_mm: float = Field(ge=0)
    support_margin_mm: float = Field(ge=0)
    build_width_mm: float = Field(gt=0)
    build_depth_mm: float = Field(gt=0)
    fits_xy: bool


class GeometryCounts(BaseModel):
    degenerate_triangles: int = Field(ge=0)
    boundary_edges: int = Field(ge=0)
    non_manifold_edges: int = Field(ge=0)
    inconsistent_winding_edges: int = Field(ge=0)
    components: int = Field(ge=0)


class GeometryFinding(BaseSlicerResult):
    check: GeometryCheck
    severity: GeometrySeverity
    count: int = Field(gt=0)


class GeometryInspection(BaseSlicerResult):
    counts: GeometryCounts
    findings: list[GeometryFinding]
    checked: list[GeometryCheck]
    skipped: list[GeometryCheck]


class GeometryRepairResult(BaseSlicerResult):
    output_path: FilePath
    removed_degenerate_triangles: int = Field(ge=0)
    remaining: GeometryInspection

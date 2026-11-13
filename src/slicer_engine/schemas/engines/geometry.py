from enum import StrEnum

from pydantic import BaseModel, Field

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "GeometryCheck",
    "GeometryCounts",
    "GeometryFinding",
    "GeometryInspection",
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

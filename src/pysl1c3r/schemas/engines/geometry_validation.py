from typing import Literal

from pydantic import BaseModel, Field, FilePath

__all__ = [
    "GeometryCheck",
    "GeometryFinding",
    "GeometryValidationReport",
    "STLRepairChanges",
    "STLRepairReport",
]

GeometryCheck = Literal[
    "open_edges",
    "non_manifold_edges",
    "inconsistent_winding",
    "degenerate_faces",
    "disconnected_components",
    "orientation",
    "self_intersections",
]


class GeometryFinding(BaseModel):
    code: Literal[
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "inward_orientation",
        "self_intersections",
        "degenerate_faces",
        "disconnected_components",
    ]
    severity: Literal["error", "warning"]
    count: int | None = Field(default=None, ge=1)


class GeometryValidationReport(BaseModel):
    findings: list[GeometryFinding]
    checked: list[GeometryCheck]
    skipped: list[GeometryCheck]


class STLRepairChanges(BaseModel):
    edges_fixed: int = Field(ge=0)
    degenerate_facets: int = Field(ge=0)
    facets_removed: int = Field(ge=0)
    facets_reversed: int = Field(ge=0)
    backwards_edges: int = Field(ge=0)


class STLRepairReport(BaseModel):
    output_path: FilePath
    before: GeometryValidationReport
    after: GeometryValidationReport
    changes: STLRepairChanges

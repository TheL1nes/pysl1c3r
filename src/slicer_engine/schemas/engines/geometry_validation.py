from typing import Literal

from pydantic import Field, FilePath

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "GeometryBackend",
    "GeometryCheck",
    "GeometryFinding",
    "GeometryFindingCode",
    "GeometryValidationReport",
    "STLRepairChanges",
    "STLRepairReport",
]

GeometryBackend = Literal["prusa", "orca"]

GeometryCheck = Literal[
    "open_edges",
    "non_manifold_edges",
    "non_manifold_vertices",
    "inconsistent_winding",
    "degenerate_faces",
    "disconnected_components",
    "orientation",
    "self_intersections",
]


GeometryFindingCode = Literal[
    "open_edges",
    "non_manifold_edges",
    "non_manifold_vertices",
    "inconsistent_winding",
    "inward_orientation",
    "degenerate_faces",
    "disconnected_components",
]


class GeometryFinding(BaseSlicerResult):
    code: GeometryFindingCode
    severity: Literal["error", "warning"]
    count: int | None = Field(default=None, ge=1)


class GeometryValidationReport(BaseSlicerResult):
    findings: list[GeometryFinding]
    checked: list[GeometryCheck]
    skipped: list[GeometryCheck]


class STLRepairChanges(BaseSlicerResult):
    edges_fixed: int | None = Field(ge=0)
    degenerate_facets: int | None = Field(ge=0)
    facets_removed: int | None = Field(ge=0)
    facets_reversed: int | None = Field(ge=0)
    backwards_edges: int | None = Field(ge=0)


class STLRepairReport(BaseSlicerResult):
    output_path: FilePath
    before: GeometryValidationReport
    after: GeometryValidationReport
    changes: STLRepairChanges

from typing import Literal

from pydantic import Field

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "GeometryCheck",
    "GeometryFinding",
    "GeometryValidationReport",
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


class GeometryFinding(BaseSlicerResult):
    code: Literal[
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "inward_orientation",
        "degenerate_faces",
        "disconnected_components",
    ]
    severity: Literal["error", "warning"]
    count: int | None = Field(default=None, ge=1)


class GeometryValidationReport(BaseSlicerResult):
    findings: list[GeometryFinding]
    checked: list[GeometryCheck]
    skipped: list[GeometryCheck]

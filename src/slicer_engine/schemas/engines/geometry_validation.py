from typing import Literal

from pydantic import BaseModel, Field

__all__ = ["GeometryCheck", "GeometryFinding", "GeometryValidationReport"]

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
        "degenerate_faces",
        "disconnected_components",
    ]
    severity: Literal["error", "warning"]
    count: int | None = Field(default=None, ge=1)


class GeometryValidationReport(BaseModel):
    findings: list[GeometryFinding]
    checked: list[GeometryCheck]
    skipped: list[GeometryCheck]

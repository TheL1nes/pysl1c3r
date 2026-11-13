from typing import Literal

from pydantic import BaseModel, Field

__all__ = ["GeometryFinding", "GeometryValidationReport"]


class GeometryFinding(BaseModel):
    code: Literal["open_edges", "degenerate_faces", "disconnected_components"]
    severity: Literal["error", "warning"]
    count: int | None = Field(default=None, ge=1)


class GeometryValidationReport(BaseModel):
    findings: list[GeometryFinding]
    checked: list[
        Literal["open_edges", "degenerate_faces", "disconnected_components"]
    ]
    skipped: list[
        Literal["non_manifold_edges", "orientation", "self_intersections"]
    ]

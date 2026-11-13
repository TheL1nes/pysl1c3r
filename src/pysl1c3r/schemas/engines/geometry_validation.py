from typing import Literal

from pydantic import BaseModel, Field, FilePath

from pysl1c3r.core import BaseSlicerResult

__all__ = [
    "GeometryCheck",
    "GeometryFinding",
    "GeometryValidationReport",
    "Project3MFGeometryPart",
    "Project3MFGeometryReport",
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


class Project3MFGeometryPart(BaseSlicerResult):
    object_index: int = Field(ge=0)
    object_name: str
    part_index: int = Field(ge=0)
    part_name: str
    geometry: GeometryValidationReport


class Project3MFGeometryReport(BaseSlicerResult):
    parts: list[Project3MFGeometryPart]
    skipped: list[
        Literal[
            "instance_transforms",
            "inter_part_intersections",
            "non_model_parts",
            "plate_selection",
        ]
    ]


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

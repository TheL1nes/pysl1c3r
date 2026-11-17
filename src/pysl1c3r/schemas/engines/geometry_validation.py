from typing import Literal

from pydantic import BaseModel, Field, FilePath

from pysl1c3r.core import BaseSlicerResult

__all__ = [
    "GeometryCheck",
    "GeometryFinding",
    "GeometryValidationReport",
    "ModelGeometryPart",
    "ModelGeometryReport",
    "STLRepairChanges",
    "STLRepairReport",
]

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


class GeometryFinding(BaseModel):
    code: Literal[
        "open_edges",
        "non_manifold_edges",
        "non_manifold_vertices",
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


class ModelGeometryPart(BaseSlicerResult):
    object_index: int = Field(ge=0)
    object_name: str
    part_index: int = Field(ge=0)
    part_name: str
    geometry: GeometryValidationReport


class ModelGeometryReport(BaseSlicerResult):
    source_format: Literal["stl", "3mf", "obj", "step", "bin"]
    parts: list[ModelGeometryPart]
    placed_surface_intersections: bool | None
    skipped: list[
        Literal[
            "instance_transforms",
            "inter_part_intersections",
            "non_model_parts",
            "plate_selection",
            "cad_topology",
            "unloaded_resources",
            "placed_surface_intersections",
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

from pydantic import FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.geometry_validation import (
    GeometryFinding,
    GeometryValidationReport,
)

__all__ = ["validate_stl_geometry"]

STL_SUFFIX = ".stl"


@validate_call
def validate_stl_geometry(file: FilePath) -> GeometryValidationReport:
    if file.suffix.lower() != STL_SUFFIX:
        raise ValueError("Geometry validation requires an STL file")
    diagnostics = prusa.inspect_stl(str(file.resolve()))
    findings: list[GeometryFinding] = []
    if diagnostics.open_edges:
        findings.append(
            GeometryFinding(
                code="open_edges",
                severity="error",
                count=diagnostics.open_edges,
            )
        )
    if diagnostics.degenerate_faces:
        findings.append(
            GeometryFinding(
                code="degenerate_faces",
                severity="error",
                count=diagnostics.degenerate_faces,
            )
        )
    if diagnostics.disconnected:
        findings.append(
            GeometryFinding(code="disconnected_components", severity="warning")
        )
    return GeometryValidationReport(
        findings=findings,
        checked=["open_edges", "degenerate_faces", "disconnected_components"],
        skipped=["non_manifold_edges", "orientation", "self_intersections"],
    )

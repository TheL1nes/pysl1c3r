from pydantic import FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.geometry_validation import (
    GeometryCheck,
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
    if diagnostics.non_manifold_edges:
        findings.append(
            GeometryFinding(
                code="non_manifold_edges",
                severity="error",
                count=diagnostics.non_manifold_edges,
            )
        )
    if diagnostics.inconsistent_winding_edges:
        findings.append(
            GeometryFinding(
                code="inconsistent_winding",
                severity="error",
                count=diagnostics.inconsistent_winding_edges,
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
    if diagnostics.outward_orientation is False:
        findings.append(
            GeometryFinding(code="inward_orientation", severity="error")
        )
    checked: list[GeometryCheck] = [
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "degenerate_faces",
    ]
    skipped: list[GeometryCheck] = ["self_intersections"]
    if diagnostics.disconnected is None:
        skipped.append("disconnected_components")
    else:
        checked.append("disconnected_components")
    if diagnostics.outward_orientation is None:
        skipped.insert(0, "orientation")
    else:
        checked.append("orientation")
    return GeometryValidationReport(
        findings=findings, checked=checked, skipped=skipped
    )

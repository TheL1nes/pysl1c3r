import os
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import FilePath, validate_call

from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.geometry_validation import (
    GeometryCheck,
    GeometryFinding,
    GeometryValidationReport,
    STLRepairChanges,
    STLRepairReport,
)

__all__ = ["repair_stl_geometry", "validate_stl_geometry"]

STL_SUFFIX = ".stl"


def geometry_findings(
    diagnostics: prusa.STLDiagnostics,
) -> list[GeometryFinding]:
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
    if diagnostics.self_intersections:
        findings.append(
            GeometryFinding(code="self_intersections", severity="error")
        )
    return findings


@validate_call
def validate_stl_geometry(
    file: FilePath, *, check_self_intersections: bool = True
) -> GeometryValidationReport:
    if file.suffix.lower() != STL_SUFFIX:
        raise ValueError("Geometry validation requires an STL file")
    diagnostics = prusa.inspect_stl(
        str(file.resolve()), check_self_intersections
    )
    findings = geometry_findings(diagnostics)
    checked: list[GeometryCheck] = [
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "degenerate_faces",
    ]
    skipped: list[GeometryCheck] = []
    if diagnostics.self_intersections is None:
        skipped.append("self_intersections")
    else:
        checked.append("self_intersections")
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


@validate_call
def repair_stl_geometry(
    file: FilePath, *, output_path: Path
) -> STLRepairReport:
    if output_path.suffix.lower() != STL_SUFFIX:
        raise ValueError("Geometry repair requires an STL output file")
    before = validate_stl_geometry(file)
    output_path = output_path.absolute()
    with TemporaryDirectory(dir=output_path.parent) as directory:
        repaired = Path(directory) / "repaired.stl"
        stats = prusa.repair_stl(str(file.resolve()), str(repaired))
        after = validate_stl_geometry(repaired)
        changes = STLRepairChanges(
            edges_fixed=stats.edges_fixed,
            degenerate_facets=stats.degenerate_facets,
            facets_removed=stats.facets_removed,
            facets_reversed=stats.facets_reversed,
            backwards_edges=stats.backwards_edges,
        )
        os.link(repaired, output_path)
    return STLRepairReport(
        output_path=output_path, before=before, after=after, changes=changes
    )

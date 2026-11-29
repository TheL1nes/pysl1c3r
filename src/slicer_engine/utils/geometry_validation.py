import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from pydantic import FilePath, validate_call

from slicer_engine.core import COMMON_ALLOWED_MESH_FILES
from slicer_engine.engines.orca_slicer import orca
from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.geometry_validation import (
    GeometryCheck,
    GeometryFinding,
    GeometryFindingCode,
    GeometryValidationReport,
    STLRepairChanges,
    STLRepairReport,
)

__all__ = ["repair_stl_geometry", "validate_geometry"]

STL_SUFFIX = ".stl"


@validate_call
def validate_geometry(
    file: FilePath, *, backend: Literal["prusa", "orca"] = "orca"
) -> GeometryValidationReport:
    if file.suffix.lower() not in COMMON_ALLOWED_MESH_FILES:
        raise ValueError("Unsupported model format for geometry validation")
    inspect = {"prusa": prusa.inspect_geometry, "orca": orca.inspect_geometry}[
        backend
    ]
    diagnostics = inspect(str(file.resolve()))
    counted_checks: tuple[tuple[GeometryFindingCode, int], ...] = (
        ("open_edges", diagnostics.open_edges),
        ("non_manifold_edges", diagnostics.non_manifold_edges),
        ("inconsistent_winding", diagnostics.inconsistent_winding_edges),
        ("degenerate_faces", diagnostics.degenerate_faces),
    )
    findings = [
        GeometryFinding(code=check, severity="error", count=count)
        for check, count in counted_checks
        if count
    ]
    if diagnostics.non_manifold_vertices:
        findings.append(
            GeometryFinding(code="non_manifold_vertices", severity="error")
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
    optional_checks: tuple[tuple[GeometryCheck, bool | None], ...] = (
        ("non_manifold_vertices", diagnostics.non_manifold_vertices),
        ("disconnected_components", diagnostics.disconnected),
        ("orientation", diagnostics.outward_orientation),
    )
    for check, result in optional_checks:
        if result is None:
            skipped.append(check)
        else:
            checked.append(check)
    return GeometryValidationReport(
        findings=findings, checked=checked, skipped=skipped
    )


@validate_call
def repair_stl_geometry(
    file: FilePath,
    *,
    output_path: Path,
    backend: Literal["prusa", "orca"] = "orca",
) -> STLRepairReport:
    if (
        file.suffix.lower() != STL_SUFFIX
        or output_path.suffix.lower() != STL_SUFFIX
    ):
        raise ValueError("Geometry repair requires STL input and output files")
    before = validate_geometry(file, backend=backend)
    repair = {"prusa": prusa.repair_stl, "orca": orca.repair_stl}[backend]
    output_path = output_path.absolute()
    with TemporaryDirectory(dir=output_path.parent) as directory:
        repaired = Path(directory) / "repaired.stl"
        stats = repair(str(file.resolve()), str(repaired))
        after = validate_geometry(repaired, backend=backend)
        changes = STLRepairChanges.model_validate(stats, from_attributes=True)
        os.link(repaired, output_path)
    return STLRepairReport(
        output_path=output_path, before=before, after=after, changes=changes
    )

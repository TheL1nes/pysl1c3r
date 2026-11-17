import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from pydantic import FilePath, validate_call

from pysl1c3r.engines.dragonfruit import bindings
from pysl1c3r.engines.dragonfruit.errors import dragonfruit_errors
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.geometry_validation import (
    GeometryCheck,
    GeometryFinding,
    GeometryValidationReport,
    ModelGeometryPart,
    ModelGeometryReport,
    STLRepairChanges,
    STLRepairReport,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure

__all__ = [
    "repair_stl_geometry",
    "validate_model_geometry",
    "validate_stl_geometry",
]

STL_SUFFIX = ".stl"
THREE_MF_SUFFIX = ".3mf"


def geometry_findings(
    diagnostics: prusa.STLDiagnostics
    | orca.STLDiagnostics
    | bindings.GeometryDiagnostics,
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
    if (
        isinstance(diagnostics, bindings.GeometryDiagnostics)
        and diagnostics.non_manifold_vertices
    ):
        findings.append(
            GeometryFinding(code="non_manifold_vertices", severity="error")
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


def geometry_report(
    diagnostics: prusa.STLDiagnostics
    | orca.STLDiagnostics
    | bindings.GeometryDiagnostics,
) -> GeometryValidationReport:
    findings = geometry_findings(diagnostics)
    checked: list[GeometryCheck] = [
        "open_edges",
        "non_manifold_edges",
        "inconsistent_winding",
        "degenerate_faces",
    ]
    skipped: list[GeometryCheck] = []
    if (
        isinstance(diagnostics, bindings.GeometryDiagnostics)
        and diagnostics.non_manifold_vertices is not None
    ):
        checked.append("non_manifold_vertices")
    else:
        skipped.append("non_manifold_vertices")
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
def validate_stl_geometry(
    file: FilePath, *, check_self_intersections: bool = True
) -> GeometryValidationReport:
    if file.suffix.lower() != STL_SUFFIX:
        raise ValueError("Geometry validation requires an STL file")
    diagnostics = prusa.inspect_stl(
        str(file.resolve()), check_self_intersections
    )
    return geometry_report(diagnostics)


@validate_call
def validate_model_geometry(
    file: FilePath,
    *,
    check_self_intersections: bool = True,
    check_placed_surfaces: bool = False,
) -> ModelGeometryReport:
    suffix = file.suffix.lower()
    if suffix == ".bin":
        with dragonfruit_errors():
            diagnostics = bindings.inspect_bin(file.resolve())
        return ModelGeometryReport(
            source_format="bin",
            parts=[
                ModelGeometryPart(
                    object_index=0,
                    object_name=file.stem,
                    part_index=0,
                    part_name=file.stem,
                    geometry=geometry_report(diagnostics),
                )
            ],
            placed_surface_intersections=None,
            skipped=["placed_surface_intersections"],
        )
    if suffix == STL_SUFFIX:
        return ModelGeometryReport(
            source_format="stl",
            parts=[
                ModelGeometryPart(
                    object_index=0,
                    object_name=file.stem,
                    part_index=0,
                    part_name=file.stem,
                    geometry=validate_stl_geometry(
                        file, check_self_intersections=check_self_intersections
                    ),
                )
            ],
            placed_surface_intersections=None,
            skipped=["placed_surface_intersections"],
        )
    if suffix not in (THREE_MF_SUFFIX, ".obj", ".step", ".stp"):
        raise ValueError(
            "Geometry validation requires an STL, BIN, 3MF, OBJ or STEP file"
        )
    if suffix == THREE_MF_SUFFIX:
        source_format: Literal["3mf", "obj", "step"] = "3mf"
        inspect_3mf_structure(file)
    elif suffix == ".obj":
        source_format = "obj"
    else:
        source_format = "step"
    diagnostics = orca.inspect_model_geometry(
        str(file.resolve()), check_self_intersections, check_placed_surfaces
    )
    return ModelGeometryReport(
        source_format=source_format,
        parts=[
            ModelGeometryPart(
                object_index=part.object_index,
                object_name=part.object_name,
                part_index=part.part_index,
                part_name=part.part_name,
                geometry=geometry_report(part.geometry),
            )
            for part in diagnostics.parts
        ],
        placed_surface_intersections=diagnostics.placed_surface_intersections,
        skipped=[
            "instance_transforms",
            "inter_part_intersections",
            "non_model_parts",
            "plate_selection",
            *(["cad_topology"] if suffix in (".step", ".stp") else []),
            *(["unloaded_resources"] if suffix == THREE_MF_SUFFIX else []),
            *(
                ["placed_surface_intersections"]
                if diagnostics.placed_surface_intersections is None
                else []
            ),
        ],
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

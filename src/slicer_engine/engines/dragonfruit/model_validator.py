from pathlib import Path

from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    EstimateSettings,
    ModelInfo,
)
from slicer_engine.schemas.engines.geometry import (
    BuildPlateInspection,
    GeometryCheck,
    GeometryCounts,
    GeometryFinding,
    GeometryInspection,
    GeometrySeverity,
)

from . import bindings
from .errors import dragonfruit_errors

__all__ = ["DragonfruitModelValidator"]


class DragonfruitModelValidator(
    CommonModelValidator[ModelInfo, DragonfruitSlicerSettings]
):
    allowed_mesh_files = (".stl", ".bin")

    def inspect_build_plate(
        self, file: Path, settings: EstimateSettings
    ) -> BuildPlateInspection:
        if file.suffix.lower() not in self.allowed_mesh_files:
            raise ValueError(f"Not allowed model format: {file.suffix}")
        with dragonfruit_errors():
            result = bindings.inspect_build_plate(
                file.resolve(), settings.model_dump_json()
            )
        return BuildPlateInspection.model_validate_json(result)

    def inspect_geometry(self, file: Path) -> GeometryInspection:
        if file.suffix.lower() not in self.allowed_mesh_files:
            raise ValueError(f"Not allowed model format: {file.suffix}")
        with dragonfruit_errors():
            counts = GeometryCounts.model_validate_json(
                bindings.inspect_geometry(file.resolve())
            )
        checks = [
            (
                GeometryCheck.DEGENERATE_TRIANGLES,
                counts.degenerate_triangles,
                GeometrySeverity.ERROR,
            ),
            (
                GeometryCheck.BOUNDARY_EDGES,
                counts.boundary_edges,
                GeometrySeverity.ERROR,
            ),
            (
                GeometryCheck.NON_MANIFOLD_EDGES,
                counts.non_manifold_edges,
                GeometrySeverity.ERROR,
            ),
            (
                GeometryCheck.INCONSISTENT_WINDING,
                counts.inconsistent_winding_edges,
                GeometrySeverity.ERROR,
            ),
            (
                GeometryCheck.DISCONNECTED_COMPONENTS,
                counts.components if counts.components > 1 else 0,
                GeometrySeverity.WARNING,
            ),
        ]
        return GeometryInspection(
            counts=counts,
            findings=[
                GeometryFinding(check=check, severity=severity, count=count)
                for check, count, severity in checks
                if count
            ],
            checked=[check for check, _, _ in checks],
            skipped=[
                GeometryCheck.OUTWARD_ORIENTATION,
                GeometryCheck.SELF_INTERSECTIONS,
            ],
        )

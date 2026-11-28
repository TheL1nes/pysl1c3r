from slicer_engine.schemas.engines.bindings import (
    ConfigurationValidation,
    Estimate,
    ModelInfo,
    ProfileCompatibility,
    Result,
)

__all__ = [
    "ConfigurationValidation",
    "Estimate",
    "GeometryDiagnostics",
    "ModelInfo",
    "ProfileCompatibility",
    "Result",
    "STLRepairStats",
    "check_profile_compatibility",
    "export_project",
    "info",
    "inspect_geometry",
    "repair_stl",
    "run",
    "validate_configuration",
]

class GeometryDiagnostics:
    @property
    def open_edges(self) -> int: ...
    @property
    def non_manifold_edges(self) -> int: ...
    @property
    def non_manifold_vertices(self) -> bool | None: ...
    @property
    def inconsistent_winding_edges(self) -> int: ...
    @property
    def degenerate_faces(self) -> int: ...
    @property
    def disconnected(self) -> bool | None: ...
    @property
    def outward_orientation(self) -> bool | None: ...

class STLRepairStats:
    @property
    def edges_fixed(self) -> int: ...
    @property
    def degenerate_facets(self) -> int: ...
    @property
    def facets_removed(self) -> int: ...
    @property
    def facets_reversed(self) -> int: ...
    @property
    def backwards_edges(self) -> int: ...

def inspect_geometry(file: str, /) -> GeometryDiagnostics: ...
def repair_stl(file: str, output: str, /) -> STLRepairStats: ...
def check_profile_compatibility(
    options_json: str,
    printer_path: str,
    print_path: str,
    material_path: str,
    technology: str,
    /,
) -> ProfileCompatibility: ...
def validate_configuration(
    files: list[str],
    options_json: str,
    profiles: list[str],
    transforms_json: str,
    technology: str,
    resources: str,
    threads: int,
    release_memory: bool,
    /,
) -> ConfigurationValidation: ...
def run(
    files: list[str],
    options_json: str,
    profiles: list[str],
    transforms_json: str,
    technology: str,
    output_path: str,
    resources: str,
    threads: int,
    release_memory: bool,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

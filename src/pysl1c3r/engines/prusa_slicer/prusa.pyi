from pysl1c3r.schemas.engines.bindings import (
    ConfigurationValidation,
    Estimate,
    ModelInfo,
    ProfileCompatibility,
    Result,
    STLRepairStats,
)

__all__ = [
    "ConfigurationValidation",
    "Estimate",
    "GeometryDiagnostics",
    "ModelInfo",
    "PlacementError",
    "ProfileCompatibility",
    "Result",
    "STLRepairStats",
    "check_profile_compatibility",
    "create_project",
    "export_project",
    "info",
    "inspect_geometry",
    "render_gcode_layer",
    "repair_stl",
    "run",
    "validate_configuration",
]

def render_gcode_layer(
    file: str,
    layers: list[int],
    width: int,
    height: int,
    palette: str,
    view: str,
    roles: list[str],
    travel: bool,
    overlay: bool,
    /,
) -> tuple[list[bytes], dict[str, list[int]], dict[int, dict[str, float]]]: ...

class PlacementError(Exception): ...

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
    plate_id: int = ...,
    priority_profiles: list[int] = ...,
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
    plate_id: int = ...,
    priority_profiles: list[int] = ...,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...
def create_project(project_json: str, output_path: str, /) -> None: ...

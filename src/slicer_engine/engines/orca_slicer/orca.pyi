from slicer_engine.schemas.engines.bindings import (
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
    "MaterialAssignment",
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

class MaterialAssignment:
    def __init__(
        self, object_index: int, part_index: int | None, filament_slot: int
    ) -> None: ...

def inspect_geometry(file: str, /) -> GeometryDiagnostics: ...
def repair_stl(file: str, output: str, /) -> STLRepairStats: ...
def check_profile_compatibility(
    options_json: str,
    profiles: list[str],
    printer_name: str,
    print_name: str,
    filament_names: list[str],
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
    filament_count: int = ...,
    assignments: list[MaterialAssignment] = ...,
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
    filament_count: int = ...,
    assignments: list[MaterialAssignment] = ...,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

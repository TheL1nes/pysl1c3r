from typing import Literal

from pysl1c3r.schemas.engines.bindings import (
    ConfigurationValidation,
    ModelInfo,
    ProfileCompatibility,
    STLRepairStats,
)
from pysl1c3r.schemas.engines.bindings import (
    Estimate as BaseEstimate,
)
from pysl1c3r.schemas.engines.bindings import (
    Result as BaseResult,
)

__all__ = [
    "ConfigurationValidation",
    "Estimate",
    "FilamentUsage",
    "GeometryDiagnostics",
    "MaterialAssignment",
    "ModelInfo",
    "OrcaWarning",
    "PlacementError",
    "PreparedMesh",
    "ProfileCompatibility",
    "Result",
    "STLRepairStats",
    "check_profile_compatibility",
    "create_project",
    "export_project",
    "info",
    "inspect_geometry",
    "prepare_mesh",
    "render_model_png",
    "repair_stl",
    "run",
    "validate_configuration",
]

def render_model_png(
    file: str,
    width: int,
    height: int,
    view: Literal["isometric", "top"],
    background: tuple[int, int, int, int],
    model_color: tuple[int, int, int],
    material_colors: bool = False,
    material_palette: list[str] = ...,
    prusa_project: bool = False,
    /,
) -> bytes: ...

class PlacementError(Exception): ...

class PreparedMesh:
    @property
    def info(self) -> ModelInfo: ...
    @property
    def transform(self) -> list[list[float]]: ...

def prepare_mesh(
    file: str,
    output_path: str,
    operations: list[
        tuple[Literal["auto_orient", "center"], None]
        | tuple[Literal["rotate_z"], float]
    ],
    /,
) -> PreparedMesh: ...

class FilamentUsage:
    @property
    def filament_slot(self) -> int: ...
    @property
    def material_g(self) -> float: ...
    @property
    def material_ml(self) -> float: ...
    @property
    def model_material_g(self) -> float: ...
    @property
    def model_material_ml(self) -> float: ...
    @property
    def support_material_g(self) -> float: ...
    @property
    def support_material_ml(self) -> float: ...

class OrcaWarning:
    @property
    def source(self) -> Literal["native"]: ...
    @property
    def level(self) -> int: ...
    @property
    def message(self) -> str: ...
    @property
    def code(self) -> str: ...

class Estimate(BaseEstimate):
    @property
    def warnings(self) -> list[OrcaWarning]: ...
    @property
    def filaments(self) -> list[FilamentUsage]: ...

class Result(BaseResult):
    @property
    def estimate(self) -> Estimate: ...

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
    plate_id: int = ...,
    plate_instances: list[list[int]] = ...,
    priority_profiles: list[int] = ...,
    filament_option_keys: list[str] = ...,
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
    plate_id: int = ...,
    plate_instances: list[list[int]] = ...,
    priority_profiles: list[int] = ...,
    filament_option_keys: list[str] = ...,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...
def create_project(project_json: str, output_path: str, /) -> None: ...

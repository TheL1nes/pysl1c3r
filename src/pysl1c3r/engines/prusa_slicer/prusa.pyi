from typing import Literal

from pysl1c3r.schemas.engines.bindings import (
    Estimate,
    FilamentUsage,
    ModelInfo,
    Result,
)

__all__ = [
    "Estimate",
    "FilamentUsage",
    "GCodeMove",
    "ModelInfo",
    "PlacementError",
    "PlateArrangementUnsupportedError",
    "PlateNotFoundError",
    "ProfileCompatibility",
    "Result",
    "STLDiagnostics",
    "STLRepairStats",
    "check_prusa_profile_compatibility",
    "export_project",
    "fits_prusa_build_volume",
    "info",
    "inspect_stl",
    "prusa_plate_objects",
    "read_gcode_moves",
    "repair_stl",
    "run",
    "validate_prusa_configuration",
]

class PlacementError(Exception): ...
class PlateNotFoundError(Exception): ...
class PlateArrangementUnsupportedError(Exception): ...

class ProfileCompatibility:
    @property
    def checked(self) -> bool: ...
    @property
    def errors(self) -> list[tuple[str, str]]: ...

class STLDiagnostics:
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
    @property
    def self_intersections(self) -> bool | None: ...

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

class GCodeMove:
    @property
    def layer(self) -> int: ...
    @property
    def tool(self) -> int: ...
    @property
    def extrusion(self) -> bool: ...
    @property
    def start(self) -> tuple[float, float, float]: ...
    @property
    def end(self) -> tuple[float, float, float]: ...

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
    plate_id: int = 0,
    filament_count: int = 0,
    validate_only: bool = False,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def inspect_stl(
    file: str, check_self_intersections: bool = True
) -> STLDiagnostics: ...
def repair_stl(file: str, output: str, /) -> STLRepairStats: ...
def prusa_plate_objects(
    file: str,
    options_json: str,
    profiles: list[str],
    technology: Literal["fdm", "sla"],
    plate_id: int,
    /,
) -> list[tuple[str, int]]: ...
def validate_prusa_configuration(
    options_json: str, profiles: list[str], technology: Literal["fdm", "sla"], /
) -> str: ...
def check_prusa_profile_compatibility(
    options_json: str,
    printer: str,
    print_profile: str,
    material: str,
    technology: Literal["fdm", "sla"],
    /,
) -> ProfileCompatibility: ...
def fits_prusa_build_volume(
    file: str,
    options_json: str,
    profiles: list[str],
    technology: Literal["fdm", "sla"],
    transforms_json: str = "{}",
    plate_id: int = 0,
    /,
) -> bool: ...
def read_gcode_moves(file: str, layer: int | None, /) -> list[GCodeMove]: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

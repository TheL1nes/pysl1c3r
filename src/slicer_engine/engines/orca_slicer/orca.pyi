from slicer_engine.schemas.engines.bindings import (
    Estimate,
    FilamentUsage,
    ModelInfo,
    Result,
)

__all__ = [
    "Estimate",
    "FilamentUsage",
    "GCodeTemplateError",
    "ModelInfo",
    "OrcaConfigurationError",
    "PlacementError",
    "PreparedMesh",
    "Result",
    "SlicingObjectsError",
    "export_project",
    "fits_orca_build_volume",
    "info",
    "info_plate",
    "prepare_mesh",
    "run",
    "validate_orca_configuration",
]

class PlacementError(Exception): ...
class GCodeTemplateError(Exception): ...
class SlicingObjectsError(Exception): ...
class OrcaConfigurationError(Exception): ...

class PreparedMesh:
    info: ModelInfo
    transform: list[list[float]]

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
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def info_plate(file: str, plate_id: int, /) -> ModelInfo: ...
def validate_orca_configuration(
    options_json: str, profiles: list[str], filament_count: int, /
) -> dict[str, str]: ...
def fits_orca_build_volume(
    file: str,
    options_json: str,
    profiles: list[str],
    filament_count: int,
    transforms_json: str = "{}",
    plate_id: int = 0,
    /,
) -> bool: ...
def prepare_mesh(
    file: str, output_path: str, auto_orient: bool, rotate_z: float, /
) -> PreparedMesh: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

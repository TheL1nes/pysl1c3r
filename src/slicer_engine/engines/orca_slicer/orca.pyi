from typing import Literal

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
    "MaterialAssignment",
    "ModelInfo",
    "OrcaConfigurationError",
    "PlacementError",
    "PreparedMesh",
    "PreviewInstanceNotFoundError",
    "PreviewObject",
    "PreviewObjectNotFoundError",
    "PreviewPart",
    "ProfileCompatibility",
    "Result",
    "SlicingObjectsError",
    "check_orca_profile_compatibility",
    "export_project",
    "fits_orca_build_volume",
    "info",
    "info_plate",
    "list_preview_objects",
    "prepare_mesh",
    "render_model_pixels",
    "run",
    "validate_orca_configuration",
]

class PlacementError(Exception): ...
class GCodeTemplateError(Exception): ...
class SlicingObjectsError(Exception): ...
class OrcaConfigurationError(Exception): ...

class MaterialAssignment:
    def __init__(
        self, object_index: int, part_index: int | None, filament_slot: int
    ) -> None: ...

class PreviewObjectNotFoundError(Exception): ...
class PreviewInstanceNotFoundError(Exception): ...

class ProfileCompatibility:
    @property
    def checked(self) -> bool: ...
    @property
    def errors(self) -> list[tuple[str, str]]: ...

class PreparedMesh:
    info: ModelInfo
    transform: list[list[float]]

class PreviewPart:
    part_index: int
    name: str
    role: Literal[
        "model",
        "negative",
        "modifier",
        "support_blocker",
        "support_enforcer",
        "unknown",
    ]

class PreviewObject:
    object_index: int
    name: str
    instance_count: int
    parts: list[PreviewPart]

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
    material_assignments: list[MaterialAssignment] = ...,
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def info_plate(file: str, plate_id: int, /) -> ModelInfo: ...
def validate_orca_configuration(
    options_json: str, profiles: list[str], filament_count: int, /
) -> dict[str, str]: ...
def check_orca_profile_compatibility(
    options_json: str,
    profiles: list[str],
    printer_name: str,
    print_name: str,
    filament_names: list[str],
    /,
) -> ProfileCompatibility: ...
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
def render_model_pixels(
    file: str,
    width: int,
    height: int,
    view: Literal["isometric", "top"],
    background: tuple[int, int, int, int],
    plate_id: int,
    object_index: int | None,
    instance_index: int | None,
    /,
) -> bytes: ...
def list_preview_objects(
    file: str, plate_id: int, /
) -> list[PreviewObject]: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

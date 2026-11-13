from slicer_engine.schemas.engines.bindings import Estimate, ModelInfo, Result

__all__ = [
    "Estimate",
    "ModelInfo",
    "PlacementError",
    "PlateArrangementUnsupportedError",
    "PlateNotFoundError",
    "Result",
    "export_project",
    "info",
    "run",
]

class PlacementError(Exception): ...
class PlateNotFoundError(Exception): ...
class PlateArrangementUnsupportedError(Exception): ...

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
    /,
) -> Result: ...
def info(file: str, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

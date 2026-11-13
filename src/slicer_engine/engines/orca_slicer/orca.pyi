from slicer_engine.schemas.engines.bindings import Estimate, ModelInfo, Result

__all__ = [
    "Estimate",
    "ModelInfo",
    "Result",
    "export_project",
    "info",
    "info_plate",
    "run",
]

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
def info_plate(file: str, plate_id: int, /) -> ModelInfo: ...
def export_project(files: list[str], output_path: str, /) -> None: ...

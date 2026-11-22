from slicer_engine.schemas.engines.bindings import Estimate, ModelInfo, Result

__all__ = [
    "Estimate",
    "GeometryDiagnostics",
    "ModelInfo",
    "Result",
    "export_project",
    "info",
    "inspect_geometry",
    "run",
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

def inspect_geometry(file: str, /) -> GeometryDiagnostics: ...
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

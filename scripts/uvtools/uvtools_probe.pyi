__all__ = [
    "InvalidArchiveError",
    "Metadata",
    "UnsupportedArchiveError",
    "metadata",
    "preview_layers",
]

class InvalidArchiveError(ValueError): ...
class UnsupportedArchiveError(ValueError): ...

class Metadata:
    @property
    def layers(self) -> int: ...
    @property
    def seconds(self) -> float: ...
    @property
    def milliliters(self) -> float: ...
    @property
    def image_volume_ml(self) -> float | None: ...
    @property
    def recalculated_material_ml(self) -> float | None: ...

def metadata(
    runtime_config: str,
    assembly: str,
    dotnet_root: str,
    file: str,
    full: bool = False,
) -> Metadata: ...
def preview_layers(
    runtime_config: str,
    assembly: str,
    dotnet_root: str,
    file: str,
    first: int,
    end: int,
) -> list[bytes]: ...

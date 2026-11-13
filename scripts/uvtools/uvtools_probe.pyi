from typing import Literal

__all__ = [
    "InvalidArchiveError",
    "Metadata",
    "Thumbnail",
    "UnsupportedArchiveError",
    "metadata",
    "preview_layers",
    "thumbnails",
]

class InvalidArchiveError(ValueError): ...
class UnsupportedArchiveError(ValueError): ...

class Thumbnail:
    @property
    def width(self) -> int: ...
    @property
    def height(self) -> int: ...
    @property
    def data(self) -> bytes: ...
    @property
    def source(self) -> Literal["unknown"]: ...
    @property
    def processing(self) -> Literal["uvtools"]: ...
    @property
    def format(self) -> Literal["PNG"]: ...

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
def thumbnails(
    runtime_config: str, assembly: str, dotnet_root: str, file: str
) -> list[Thumbnail]: ...

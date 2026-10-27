from pathlib import Path
from shutil import which

from slicer_engine.core.consts.core import PATH_TO_RESOURCES

__all__ = ["get_dragonfruit_slicer"]


def get_dragonfruit_slicer() -> Path:
    bundled = (
        PATH_TO_RESOURCES / "bin" / "Dragonfruit-CLI-2.1.0-x86_64.AppImage"
    )
    if bundled.is_file():
        return bundled.resolve()
    if executable := which("dragonfruit-cli"):
        return Path(executable).resolve()
    raise FileNotFoundError(
        "dragonfruit-cli was not found on PATH or in bundled resources. Pass "
        "DragonfruitSlicerSettings(slicer_path=Path(...))."
    )

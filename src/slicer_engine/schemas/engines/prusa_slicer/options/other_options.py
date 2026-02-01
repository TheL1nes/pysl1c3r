from pathlib import Path
from typing import Literal

from pydantic import DirectoryPath

from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["OtherOptions"]


class OtherOptions(BasePrusaSlicerOptions):
    # --config-compatibility (disable, enable, enable_silent; default: enable)
    config_compatibility: (
        Literal["disable", "enable", "enable_silent"] | None
    ) = None

    # --datadir ABCD
    datadir: DirectoryPath | None = None

    # --delete-after-load ABCD
    delete_after_load: str | None = None

    # --ignore-nonexistent-config
    ignore_nonexistent_config: bool = False

    # --loglevel N (0 - 5) 0: fatal, 1: error, 2: warning, 3: info, 4: debug, 5: trace
    loglevel: Literal[0, 1, 2, 3, 4, 5] | None = None

    # --opengl-aa
    opengl_aa: bool = False

    # --opengl-compatibility
    opengl_compatibility: bool = False

    # --opengl-debug
    opengl_debug: bool = False

    # --opengl-version ABCD
    opengl_version: str | None = None

    # --output ABCD
    # The file where the output will be written (if not specified, it will be based on the input file).
    output: Path | None = None

    # --single-instance
    single_instance: bool = False

    # --threads N
    threads: int | None = None

"""Slicing a model with OrcaSlicer. Needs the x86_64 AppImage (linux/amd64).

    uv run python examples/orca_slicer_slice.py model.stl
"""

import asyncio
import sys
from pathlib import Path

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerProcessOptions,
    OrcaSlicerSlicerResult,
)

SETTINGS = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab X1 Carbon 0.4 nozzle",
    process="0.20mm Standard @BBL X1C",
    filaments=["Bambu PLA Basic @BBL X1C"],
    process_options=OrcaSlicerProcessOptions(layer_height=0.16),
)


async def slice_model(model: Path) -> OrcaSlicerSlicerResult:
    return await OrcaSlicer().slice(model, settings=SETTINGS)


def slice_model_sync(model: Path) -> OrcaSlicerSlicerResult:
    """The same from synchronous code."""
    return asyncio.run(slice_model(model))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} model.stl")

    result = slice_model_sync(Path(sys.argv[1]))
    for plate in result.plates:
        print(f"{plate.gcode_path.name}: {plate.filament_used_cm3} cm3")
        # what OrcaSlicer reported back, not what we asked for
        print(f"  layer_height {plate.slice_settings.layer_height}")

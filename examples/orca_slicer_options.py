"""Overriding OrcaSlicer options. Needs no slicer binary.

    uv run python examples/orca_slicer_options.py
"""

import asyncio
from pathlib import Path

from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.engines.orca_slicer.slice_files import (
    generate_orca_slicer_slice_files,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerFilamentOptions,
    OrcaSlicerMachineOptions,
    OrcaSlicerProcessOptions,
)

# One model per preset file, because OrcaSlicer reads each option from exactly
# one of them and ignores it anywhere else.
SETTINGS = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab X1 Carbon 0.4 nozzle",
    process="0.20mm Standard @BBL X1C",
    filaments=["Bambu PLA Basic @BBL X1C"],
    process_options=OrcaSlicerProcessOptions(
        layer_height=0.16,
        sparse_infill_density=25,
        sparse_infill_pattern="gyroid",
        enable_support=True,
    ),
    filament_options=OrcaSlicerFilamentOptions(nozzle_temperature=[215]),
    machine_options=OrcaSlicerMachineOptions(retraction_length=[0.5]),
)


async def write_presets() -> tuple[Path, ...]:
    """The JSON files OrcaSlicer is given, with our overrides merged in."""
    async with generate_orca_slicer_slice_files(SETTINGS) as files:
        return tuple(path for path in files if path is not None)


def write_presets_sync() -> tuple[Path, ...]:
    """The same from synchronous code."""
    return asyncio.run(write_presets())


if __name__ == "__main__":
    option = get_orca_slicer_config().options["sparse_infill_density"]
    print(f"sparse_infill_density: {option.type}, max {option.max}")

    for options in (
        SETTINGS.process_options,
        SETTINGS.filament_options,
        SETTINGS.machine_options,
    ):
        assert options is not None
        print(options.to_preset_overrides())

    print(f"{len(write_presets_sync())} preset files written")

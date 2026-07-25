"""Overriding PrusaSlicer options. Needs no slicer binary.

    uv run python examples/prusa_slicer_options.py
"""

import asyncio
from pathlib import Path

from slicer_engine.core.schema.prusa_slicer_config import (
    get_prusa_slicer_config,
)
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.schemas.engines.prusa_slicer.options import (
    PrusaSlicerFFFOptions,
    PrusaSlicerSLAOptions,
)

# One model per printer technology, because PrusaSlicer builds either a
# FullPrintConfig or an SLAFullPrintConfig and drops everything outside it.
SETTINGS = PSFDMSliceSettings(
    output=Path("."),
    printer_profile="Bambu Lab P1P",
    print_profile="P1P Standard - 0.20mm",
    material_profile="Bambu PLA",
    fff_options=PrusaSlicerFFFOptions(
        layer_height=0.15,
        fill_density=25,
        fill_pattern="gyroid",
        perimeters=3,
        support_material=True,
        bed_shape=[(0, 0), (250, 0), (250, 210), (0, 210)],
        first_layer_temperature=[215, 210],
    ),
)


async def build_arguments() -> list[str]:
    """The argv PrusaSlicer receives for these options."""
    options = SETTINGS.fff_options
    return options.convert_to_cli_args() if options else []


def build_arguments_sync() -> list[str]:
    """The same from synchronous code."""
    return asyncio.run(build_arguments())


if __name__ == "__main__":
    option = get_prusa_slicer_config().options["fill_density"]
    print(f"fill_density: {option.type}, range [{option.min}, {option.max}]")

    # A boolean is one token (`--flag=1`); everything else is two.
    arguments = build_arguments_sync()
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if "=" in token:
            print(token)
            index += 1
        else:
            print(token, arguments[index + 1])
            index += 2

    print(PrusaSlicerSLAOptions(exposure_time=2.5).convert_to_cli_args())

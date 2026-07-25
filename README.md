# slicer-engine

A Python library for programmatic async control of 3D printing slicers. Provides a unified async API for slicing models, retrieving model information, and exporting projects.

## Supported Slicers

| Slicer | FDM | SLA | Version |
|--------|-----|-----|---------|
| PrusaSlicer | + | + | 2.9.4 |
| OrcaSlicer | + | - | 2.3.1 |

## Installation

```bash
pip install slicer-engine
```

## Requirements

- Python 3.12+
- PrusaSlicer and/or OrcaSlicer AppImage (Linux)

## Quick Start

### Slicing a Model

```python
import asyncio
from pathlib import Path
from slicer_engine import PrusaSlicer

async def main():
    slicer = PrusaSlicer()

    result = await slicer.slice(Path("model.stl"))

    print(f"G-code: {result.gcode_path}")
    print(f"Print time: {result.slice_time}")

asyncio.run(main())
```

### Getting Model Information

```python
from slicer_engine import OrcaSlicer

async def main():
    slicer = OrcaSlicer()

    info = await slicer.info(Path("model.stl"))

    print(f"Size: {info[0].size_x} x {info[0].size_y} x {info[0].size_z} mm")
    print(f"Volume: {info[0].volume} mm3")
    print(f"Manifold: {info[0].manifold}")
```

### Exporting to 3MF

```python
from slicer_engine import PrusaSlicer

async def main():
    slicer = PrusaSlicer()

    result = await slicer.export_project(
        Path("model1.stl"),
        Path("model2.stl"),
        output_file_path=Path("project.3mf")
    )

    print(f"Exported: {result}")
```

## API Reference

### PrusaSlicer / PrusaSlicerFDM

```python
from slicer_engine import PrusaSlicer  # or PrusaSlicerFDM

slicer = PrusaSlicer()

info = await slicer.info(*files)
result = await slicer.slice(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

### PrusaSlicerSLA

```python
from slicer_engine import PrusaSlicerSLA

slicer = PrusaSlicerSLA()

info = await slicer.info(*files)
result = await slicer.slice(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

### OrcaSlicer

```python
from slicer_engine import OrcaSlicer

slicer = OrcaSlicer()

info = await slicer.info(*files)
result = await slicer.slice(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

## Custom Slicer Settings

### PrusaSlicer

```python
from slicer_engine import PrusaSlicer
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSlicerSettings

settings = PSFDMSlicerSettings(
    slicer_path=Path("/path/to/PrusaSlicer.AppImage"),
    printer_profile="Original Prusa i3 MK3S",
    print_profile="0.20mm QUALITY",
    material_profile="Prusament PLA",
)

slicer = PrusaSlicer(slicer_settings=settings)
```

### PrusaSlicer -- Option Overrides

PrusaSlicer builds either a `FullPrintConfig` or an `SLAFullPrintConfig` and
silently drops every option outside the one it built, so there is one generated
model per printer technology:

| Model | Options | Passed as |
|---|---|---|
| `PrusaSlicerFFFOptions` | 340 | `--option value` |
| `PrusaSlicerSLAOptions` | 129 | `--option value` |

```python
from pathlib import Path

from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.schemas.engines.prusa_slicer.options import (
    PrusaSlicerFFFOptions,
)

settings = PSFDMSliceSettings(
    output=Path("out"),
    printer_profile="Bambu Lab P1P",
    print_profile="P1P Standard - 0.20mm",
    material_profile="Bambu PLA",
    fff_options=PrusaSlicerFFFOptions(
        layer_height=0.15,
        fill_density=25,
        fill_pattern="gyroid",
        support_material=True,
        bed_shape=[(0, 0), (250, 0), (250, 210), (0, 210)],
        first_layer_temperature=[215, 210],
    ),
)
```

**Breaking change.** The 27 hand-grouped option classes are gone. The
keys are unchanged, so migration is mechanical -- drop the group, keep the
option:

| Before | After |
|---|---|
| `InfillOptions(fill_density=20)` | `PrusaSlicerFFFOptions(fill_density=20)` |
| `SupportMaterialOptions(support_material=True)` | `PrusaSlicerFFFOptions(support_material=True)` |
| `SpeedOptions(...)`, `LayersAndPerimetersOptions(...)`, … | same, all flat on `PrusaSlicerFFFOptions` |
| `sla_options.MiscOptions(...)` and friends | `PrusaSlicerSLAOptions(...)` |

Four of the old classes (`TravelMiscOptions`, `SkirtAndBrimOptions`,
`RetractMiscOptions`, `WipeTowerMiscTowerOptions`) could not be constructed at
all, and five more raised `ValueError` when building the command line for their
natural value types, so there is no shim: a shim would have to preserve those
bugs.

### OrcaSlicer -- Option Overrides

OrcaSlicer reads each option from exactly one of its three preset files, and
silently ignores an option written into the wrong one. There is one model per
preset type, generated from the OrcaSlicer sources, so the option a name refers
to and the values it accepts are the slicer's own:

| Model | Written into | Covers |
|---|---|---|
| `OrcaSlicerProcessOptions` | process preset | 310 print options |
| `OrcaSlicerFilamentOptions` | every filament preset | 99 per-filament options |
| `OrcaSlicerMachineOptions` | machine preset | 127 printer options, incl. retraction and Z-hop |

```python
from pathlib import Path

from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerFilamentOptions,
    OrcaSlicerMachineOptions,
    OrcaSlicerProcessOptions,
)

settings = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab X1 0.4 nozzle",
    process="0.20mm Standard @BBL X1C",
    filaments=["Bambu PLA Basic @BBL X1C"],
    process_options=OrcaSlicerProcessOptions(
        outer_wall_speed=100,
        travel_speed=500,
        sparse_infill_density=20,
        sparse_infill_pattern="gyroid",
        enable_support=True,
        support_type="tree(auto)",
        fuzzy_skin="external",
        fuzzy_skin_thickness=0.3,
    ),
    filament_options=OrcaSlicerFilamentOptions(
        nozzle_temperature=[215],
        fan_min_speed=[30],
        fan_max_speed=[100],
    ),
    machine_options=OrcaSlicerMachineOptions(
        retraction_length=[0.5],
        z_hop=[0.3],
    ),
)

slicer = OrcaSlicer()
result = await slicer.slice(Path("model.stl"), settings=settings)
```

Anything OrcaSlicer would drop is rejected when the model is built, rather than
producing a slice that quietly used the default:

```python
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerProcessOptions

OrcaSlicerProcessOptions(fuzzy_skin_point_dist=0.3)   # no such option; it is fuzzy_skin_point_distance
OrcaSlicerProcessOptions(sparse_infill_density=120)   # above the maximum of 100
OrcaSlicerProcessOptions(skirt_type="draft_shield")   # not one of combined, perobject
OrcaSlicerProcessOptions(retraction_length=[0.5])     # a machine option; use machine_options
```

To look an option up rather than guess it:

```python
from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config

option = get_orca_slicer_config().options["sparse_infill_density"]

print(option.type)             # coPercent
print(option.min, option.max)  # 0.0 100.0
print(option.default)          # 20
print(option.scopes)           # ('print',)
```

### OrcaSlicer -- Slice Results

`result.plates[i].slice_settings` is the effective configuration OrcaSlicer
reported back in the G-code, i.e. the same option set read the other way round:

```python
plate = result.plates[0]

print(plate.filament_used_cm3, plate.estimated_time)
print(plate.slice_settings.layer_height)         # what was actually used
print(plate.slice_settings.nozzle_temperature)   # [215.0]
```

## Examples

Runnable scripts in [`examples/`](examples), each exposing an async function and a
`_sync` wrapper for callers without an event loop:

| Example | Needs a slicer binary |
|---|---|
| [`orca_slicer_options.py`](examples/orca_slicer_options.py) -- overriding and inspecting options | no |
| [`orca_slicer_slice.py`](examples/orca_slicer_slice.py) -- slicing and reading the result back | yes (linux/amd64) |

```bash
uv run python examples/orca_slicer_options.py
uv run python examples/orca_slicer_slice.py model.stl
```

`src/tests/unit/test_documentation.py` executes them, and the snippets above, so
neither can drift from the API.

## Architecture

Strictly layered (enforced by `import-linter`):

```
engines -> schemas -> utils -> core
```

- `core/` -- Base Pydantic schemas, exceptions, types, constants
- `schemas/` -- Concrete Pydantic settings/result models per slicer
- `utils/` -- AppImage path discovery
- `engines/` -- Slicer implementations (FDM and SLA variants)

## Project Structure

```
slicer_engine/
|-- core/                    # Core utilities and schemas
|   |-- exceptions/          # Error classes
|   |-- schema/              # Base Pydantic models
|   |-- types/               # Type definitions
|   +-- utils/               # Helper functions
|-- engines/
|   |-- base/                # Abstract base classes
|   |-- common/              # Shared engine components
|   |-- orca_slicer/         # OrcaSlicer implementation
|   +-- prusa_slicer/        # PrusaSlicer implementation
|       |-- common/          # Shared PS components
|       |-- fdm/             # FDM-specific code
|       +-- sla/             # SLA-specific code
|-- schemas/                 # Pydantic schemas for settings/results
+-- utils/                   # Utility functions
```

## Development

```bash
# Install dependencies
uv sync --all-groups

# Run tests
uv run pytest

# Run linting
uv run ruff check .
uv run ruff format .

# Type checking
uv run pyright

# Validate layered architecture
uv run lint-imports --verbose
```

### Running Integration Tests

Integration tests require Docker with FUSE device support (for AppImage extraction):

```bash
docker build . --file Dockerfile.test -t run_tests

docker run \
  --device /dev/fuse \
  --rm \
  --security-opt apparmor:unconfined \
  --cap-add SYS_ADMIN \
  run_tests \
  bash -c "uv run pytest"
```

### Regenerating the OrcaSlicer option definition

Option names, types, ranges, enum values and defaults are generated from the
OrcaSlicer C++ sources at the tag matching the bundled AppImage:

```bash
uv run python -m tools.slicer_config_def --slicer orca --src ../OrcaSlicer
```

Sources are read with `git show`, so the checkout is neither built nor mutated.

### CI Pipeline

`.gitlab-ci.yml` runs lint-imports, pyright and ruff via the shared
`python-quality` component, then shards the test suite with `pytest-split` across
8 parallel kaniko builds of `Dockerfile.ci` (ubuntu 24.04, for the glibc the
OrcaSlicer AppImage needs). Each shard's `--group N` runs as the final build step
with `--no-push`, so a failing test fails the build.

## License

Proprietary - LayersFactory

## Author

Illia Bahlai - layersfactory@3dcra.eu

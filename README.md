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
- A PrusaSlicer and/or OrcaSlicer installation — see below

## Platform Support

The slicer binaries are **not** shipped in the package. On Linux x86_64 the
library downloads the tested build on first use and caches it; everywhere else
it locates an existing installation.

| Platform | PrusaSlicer (FDM + SLA) | OrcaSlicer (FDM) | How the binary is obtained |
|---|---|---|---|
| Linux x86_64 | supported | supported | downloaded automatically, checksum-pinned, cached |
| Linux aarch64 | not available | not available | upstream publishes x86_64 AppImages only |
| macOS (Intel + Apple Silicon) | supported | supported | you install it; `.app` bundles are found automatically |
| Windows | supported | **not yet** | you install it |

**Windows + PrusaSlicer** must run `prusa-slicer-console.exe`. The plain
`prusa-slicer.exe` is a GUI-subsystem binary that detaches from the console and
writes nothing to a pipe, so no output can be parsed. The library prefers the
`-console` variant automatically.

**Windows + OrcaSlicer** raises `UnsupportedPlatformError`. OrcaSlicer ships only
a GUI executable that calls `AttachConsole(ATTACH_PARENT_PROCESS)` and reopens
`CONOUT$` at startup ([PR #9450](https://github.com/OrcaSlicer/OrcaSlicer/pull/9450)),
replacing the inherited pipe — a dedicated console build was declined upstream
([PR #9232](https://github.com/OrcaSlicer/OrcaSlicer/pull/9232)). Support is
planned once OrcaSlicer >= 2.4.0 can be required there and its `--logfile` flag
used instead.

### Pointing at a specific installation

Set an environment variable to a binary, a directory, or a macOS `.app` bundle:

```bash
export SLICER_ENGINE_PRUSA_SLICER_PATH="/Applications/PrusaSlicer.app"
export SLICER_ENGINE_ORCA_SLICER_PATH="C:\Program Files\OrcaSlicer"
export SLICER_ENGINE_CACHE_DIR="/var/cache/slicer-engine"   # download location
```

Or pass it explicitly, which bypasses discovery entirely:

```python
PrusaSlicerFDM(slicer_settings=PSFDMSlicerSettings(slicer_path=Path(...)))
```

When no slicer can be found, `SlicerNotFoundError` lists every location that was
checked and how to fix it. Results are parsed from the gcode of the versions in
the table above; a different installed version emits different config keys, so
the library warns (`SlicerVersionMismatchWarning`) when it finds one.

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

### OrcaSlicer -- Process Options

Override individual print parameters via `process_options`:

```python
from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SpeedOptions,
    InfillOptions,
    SupportOptions,
    FuzzySkinOptions,
)

settings = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab X1 0.4 nozzle",
    process="0.20mm Standard @BBL X1C",
    filaments=["Bambu PLA Basic @BBL X1C"],
    process_options=OrcaSlicerProcessOptions(
        speed=SpeedOptions(outer_wall_speed=100, travel_speed=500),
        infill=InfillOptions(sparse_infill_density="20%", sparse_infill_pattern="gyroid"),
        support=SupportOptions(enable_support=True, support_type="tree(auto)"),
        fuzzy_skin=FuzzySkinOptions(fuzzy_skin="external", fuzzy_skin_thickness=0.3),
    ),
)

slicer = OrcaSlicer()
result = await slicer.slice(Path("model.stl"), settings=settings)
```

Available process option categories: `SpeedOptions`, `InfillOptions`, `LayersAndPerimetersOptions`, `SupportOptions`, `ExtrusionWidthOptions`, `AccelerationOptions`, `RetractionOptions`, `SkirtBrimRaftOptions`, `IroningOptions`, `AdvancedOptions`, `FuzzySkinOptions`.

### OrcaSlicer -- Filament Options

Override filament parameters (temperature, cooling, fan control):

```python
from slicer_engine.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
    CoolingFanOptions,
    TemperatureOptions,
)

settings = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab X1 0.4 nozzle",
    process="0.20mm Standard @BBL X1C",
    filaments=["Bambu PLA Basic @BBL X1C"],
    filament_options=OrcaSlicerFilamentOptions(
        temperature=TemperatureOptions(nozzle_temperature=[215]),
        cooling_fan=CoolingFanOptions(fan_min_speed=30, fan_max_speed=100),
    ),
)
```

Available filament option categories: `CoolingFanOptions`, `ExhaustFanOptions`, `TemperatureOptions`, `FilamentFlowOptions`, `FilamentRetractionOptions`, `FilamentPropertiesOptions`.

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

### CI Pipeline

GitLab CI (`.gitlab-ci.yml`) splits the suite into 8 duration-balanced shards
with `pytest-split`, driven by the committed `.test_durations`. Each shard is a
separate kaniko build of `Dockerfile.ci` whose final `RUN` executes that shard —
`--no-push`, so the tests run inside the build and nothing reaches a registry.
`-n0` keeps each shard serial (xdist is on by default via `addopts`).

`Dockerfile.ci` builds on `slicer-engine-ci-base`, which carries the OS
dependencies and both slicer AppImages and sets `SLICER_ENGINE_*_SLICER_PATH`.
Rebuild it with the manual `build-ci-base` job whenever a slicer version
changes. Tests and CI are Linux-only by design.

## License

Proprietary - LayersFactory

## Author

Illia Bahlai - layersfactory@3dcra.eu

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
estimate = await slicer.estimate(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

### PrusaSlicerSLA

```python
from slicer_engine import PrusaSlicerSLA

slicer = PrusaSlicerSLA()

info = await slicer.info(*files)
result = await slicer.slice(*files, settings=None)
estimate = await slicer.estimate(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

### OrcaSlicer

```python
from slicer_engine import OrcaSlicer

slicer = OrcaSlicer()

info = await slicer.info(*files)
result = await slicer.slice(*files, settings=None)
estimate = await slicer.estimate(*files, settings=None)
path = await slicer.export_project(*files, output_file_path=path)
```

### Material and print-time estimates

All engines expose `estimate(*files, settings=...)`. PrusaSlicer FDM/SLA and OrcaSlicer accept their usual slice settings and return `PrintEstimate` from `slicer_engine.schemas.engines.estimate`. They invoke the bundled native `--estimate` extension. Prusa SLA generates supports and evaluates sliced polygons, stopping before PNG rasterization and archive export; it does not initialize UVTools. FDM and Orca generate toolpaths and feed G-code directly to their native time processors in memory, without writing G-code or running file post-processing scripts. This still requires toolpath calculation. OrcaSlicer totals include all sliced plates.

Estimates expose total `material_g`, `material_ml` and `estimated_print_time` (`timedelta`), plus `model_material_g`, `model_material_ml`, `support_material_g` and `support_material_ml`. The bundled estimators provide all seven values, using profile material densities for weights. SLA support usage includes the pad when enabled. FDM totals also include auxiliary extrusion such as skirts, brims and purging, so model plus support need not equal the total. Volumes in cm³ equal ml. Native estimates retain more precision than rounded G-code footer values.

The Prusa and Orca AppImages contain an additional native executable for `--estimate`; other commands use their original slicer binaries. An explicitly selected upstream binary without this extension cannot estimate and raises an error. The default discovery uses bundled images without replacing them with upstream downloads. Runtime estimation requires Linux x86_64 with glibc 2.39 or newer (Ubuntu 24.04); no compiler, Docker, Node.js or UVTools is used by the estimate command. The Prusa estimate executable accepts STL/OBJ/3MF; STEP conversion remains available through the original slicing executable.

Rebuild these two AppImages with `bash build_native_estimators.sh` (Docker required), or pass `prusa` / `orca` to build one. Builds run sequentially with one compiler job by default; override `CMAKE_BUILD_PARALLEL_LEVEL` only with sufficient RAM. The scripts pin upstream source revisions and base AppImage checksums, apply [the Prusa patch](native/prusa-estimate.patch) and [the Orca patch](native/orca-estimate.patch), and package native libraries, source patches and build metadata. Resulting AppImages and SHA-256 sidecars are written to `src/slicer_engine/resources/bin/`.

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

`src/tests/integration/engines/test_estimate.py` compares estimates with real PrusaSlicer FDM/Orca G-code statistics and Prusa SLA archive metadata, including support usage. It requires the extended bundled slicers and the system libraries installed by `Dockerfile.test`. UVTools is not needed for these tests. Run it with `APPIMAGE_EXTRACT_AND_RUN=1 uv run pytest src/tests/integration/engines/test_estimate.py -n0`.

`test_slicers.py` checks model information, project export, invalid meshes and the effect of settings on real Prusa/Orca output. Unit tests cover CLI serialization and profile merging. The suite uses small, deterministic models instead of slicing the entire model corpus and every profile combination.

Integration tests run in an Ubuntu 24.04 container. AppImages use extract-and-run, so FUSE and privileged container access are unnecessary:

```bash
docker build . --file Dockerfile.test -t run_tests

docker run --rm run_tests
```

### CI Pipeline

CI runs one test job. Kaniko builds `Dockerfile.ci`, whose final step runs the entire suite serially with `uv run --no-sync pytest -n0`. There are no test shards or duration files. Linting and publishing remain separate jobs.

The suite enforces 100% Python line coverage for the complete `slicer_engine` package. Native AppImage behavior is checked by integration tests; the coverage percentage does not measure Rust/C++ code. Tests for download handling use local files, and error paths use controlled process responses. Running a subset of tests requires `--no-cov` or `--cov-fail-under=0`; the full suite and CI keep the 100% threshold.

## License

Proprietary - LayersFactory

## Author

Illia Bahlai - layersfactory@3dcra.eu

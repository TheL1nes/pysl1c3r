# slicer-engine

A Python library for programmatic async control of 3D printing slicers. Provides a unified async API for slicing models, retrieving model information, and exporting projects.

## Supported Slicers

| Slicer | FDM | SLA | Version |
|--------|-----|-----|---------|
| PrusaSlicer | + | + | 2.9.4 |
| OrcaSlicer | + | - | 2.3.1 |
| DragonFruit | - | + | External Rust CLI |

## Installation

```bash
pip install slicer-engine
```

## Requirements

- Python 3.12+
- PrusaSlicer and/or OrcaSlicer AppImage (Linux)
- DragonFruit CLI 2.1.0 is bundled as a Linux x86_64 AppImage (glibc 2.35+). It runs without Node.js or the GUI.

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

PrusaSlicer FDM/SLA and OrcaSlicer expose `estimate(*files, settings=...)`, which accepts the usual slice settings and returns `PrintEstimate` without exporting a print file. `material_g`, `model_material_g`, `support_material_g` and `estimated_print_time` (`timedelta`) are required. The corresponding `*_ml` volumes can be `None` when unavailable.

DragonFruit uses `DragonfruitEstimateSettings` and returns `DragonfruitEstimate`, as described below.

SLA support usage includes the pad. FDM totals also include auxiliary extrusion, so model plus support need not equal the total. Prusa and Orca estimation requires the bundled AppImages on Linux x86_64 with glibc 2.39+ (Ubuntu 24.04).

## Custom Slicer Settings

### DragonFruit SLA

```python
from pathlib import Path
from slicer_engine import DragonfruitSlicer
from slicer_engine.schemas.engines.dragonfruit import DragonfruitEstimateSettings

slicer = DragonfruitSlicer()
estimate = await slicer.estimate(
    Path("model.stl"),
    settings=DragonfruitEstimateSettings(material_density_g_ml=1.1),
)
print(estimate.material_g, estimate.support_material_g)
print(estimate.estimated_print_time)
```

`DragonfruitEstimate` extends `PrintEstimate` with layer and support counts. Configure the default profile through `DragonfruitSlicerSettings.estimate_settings`; explicitly supplied per-call fields override it. Set density, exposure and motion for your resin/printer.

`estimate(*files)` accepts closed, consistently oriented binary STL or raw `.bin` geometry. It arranges multiple files in rows on one plate and generates vertical support columns (`columns_v1`, not GUI tree supports). Models are lifted 5 mm by default; `auto_supports=False` places them on the plate. `output_mesh=Path("prepared.stl")` exports the arranged models and supports. The default estimate writes no mesh or print archive.

`slice()` and `export_project()` accept one input. Slicing requires `min_z=0` unless `DragonfruitSliceSettings.job` covers the model's Z range. `preview_layers(archive, layers=range(1, 5), output_directory=path)` extracts layers 1–4 as PNGs into an existing directory.

Rebuild with `bash scripts/build_dragonfruit_estimator.sh` (Git, C compiler, Rust 1.97.0 and Node.js required for building). To package existing binaries, use [scripts/build_dragonfruit_appimage.sh](scripts/build_dragonfruit_appimage.sh). Runtime uses the bundled AppImage without Node.js or UVTools.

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
|   |-- dragonfruit/         # DragonFruit Rust CLI (SLA)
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

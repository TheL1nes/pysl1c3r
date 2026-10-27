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

All engines expose `estimate(*files, settings=...)`. PrusaSlicer FDM/SLA and OrcaSlicer accept their usual slice settings and return `PrintEstimate` from `slicer_engine.schemas.engines.estimate`. They invoke the bundled native `--estimate` extension. Prusa SLA generates supports and evaluates sliced polygons, stopping before PNG rasterization and archive export; it does not initialize UVTools. FDM and Orca generate toolpaths and feed G-code directly to their native time processors in memory, without writing G-code or running file post-processing scripts. This still requires toolpath calculation. OrcaSlicer totals include all sliced plates. DragonFruit uses the geometry estimator described below and requires `DragonfruitEstimateSettings`.

Estimates expose total `material_g`, `material_ml` and `estimated_print_time` (`timedelta`), plus `model_material_g`, `model_material_ml`, `support_material_g` and `support_material_ml`. The bundled estimators provide all seven values, using profile material densities for weights. SLA support usage includes the pad when enabled. FDM totals also include auxiliary extrusion such as skirts, brims and purging, so model plus support need not equal the total. Volumes in cm³ equal ml. Native estimates retain more precision than rounded G-code footer values.

The Prusa and Orca AppImages contain an additional native executable for `--estimate`; other commands use their original slicer binaries. An explicitly selected upstream binary without this extension cannot estimate and raises an error. The default discovery uses bundled images without replacing them with upstream downloads. Runtime estimation requires Linux x86_64 with glibc 2.39 or newer (Ubuntu 24.04); no compiler, Docker, Node.js or UVTools is used by the estimate command. The Prusa estimate executable accepts STL/OBJ/3MF; STEP conversion remains available through the original slicing executable.

Rebuild these two AppImages with `bash build_native_estimators.sh` (Docker required), or pass `prusa` / `orca` to build one. Builds run sequentially with one compiler job by default; override `CMAKE_BUILD_PARALLEL_LEVEL` only with sufficient RAM. The scripts pin upstream source revisions and base AppImage checksums, apply [the Prusa patch](native/prusa-estimate.patch) and [the Orca patch](native/orca-estimate.patch), and package native libraries, source patches and build metadata. Resulting AppImages and SHA-256 sidecars are written to `src/slicer_engine/resources/bin/`.

## Custom Slicer Settings

### DragonFruit SLA

For fast quotes, use `estimate()`. It makes one AppImage call, generates support columns in memory and returns material usage plus estimated print time without generating layer images:

```python
from pathlib import Path
from slicer_engine import DragonfruitSlicer
from slicer_engine.schemas.engines.dragonfruit import DragonfruitEstimateSettings

async def quote_resin():
    result = await DragonfruitSlicer().estimate(
        Path("model.stl"),
        settings=DragonfruitEstimateSettings(
            material_density_g_ml=1.1,
            exposure_time_s=2.5,
            bottom_exposure_time_s=30,
            bottom_layer_count=6,
            lift_distance_mm=5,
            lift_speed_mm_min=60,
            retract_speed_mm_min=180,
            layer_height_mm=0.05,
        ),
    )
    print(result.material_g, result.material_ml)
    print(result.model_material_g, result.model_material_ml)
    print(result.support_material_g, result.support_material_ml)
    print(result.estimated_print_time.total_seconds())
```

`material_*` is the total; `model_material_*` and `support_material_*` are its two parts. Volumes are in ml, weights in g, and `estimated_print_time` is a `timedelta`. Density, exposure and motion settings are required. Time uses the layer count (including support elevation), bottom/normal exposure, lift and retract travel, and configured before/after exposure waits. It does not model firmware overhead, acceleration or exposure-transition layers.

Volumes combine the signed model-mesh volume with analytic support-section volumes. They assume non-overlapping model shells and do not apply Boolean overlap removal or raster/anti-aliasing volume corrections.

The AppImage includes an additional native `estimate` command implemented in [native/dragonfruit-estimate.rs](native/dragonfruit-estimate.rs). It links the pinned DragonFruit geometry and island-component crates. `columns_v1` is this library's support strategy: vertical rays locate the solid intervals and the gaps below them, including cavity roofs and gaps between separate parts. DragonFruit's RLE component labeling groups the contact footprints; straight columns have tapered tips and plate bases. This estimates that generated geometry; it differs from DragonFruit GUI tree supports. No raft is added. Support spacing and diameters can be configured; the projection defaults to 0.3 mm and two CPU threads. Finer projections can find smaller features and require more work.

Models are centered in XY and lifted 5 mm by default. `auto_supports=False` estimates the model on the plate with zero support usage. Inputs must form a closed, consistently oriented mesh; tiny STL seams are welded at the island scanner's 0.00001 mm precision. Open or non-manifold input fails instead of returning an unreliable volume. The estimator rejects parts that do not fit the configured build plate.

Pass `output_mesh=Path("prepared.stl")` to inspect the model and generated columns, or slice that geometry using `slice()`. This adds mesh output work; the default quote writes no mesh or print archive. The mesh tessellates the analytic column shapes, so its volume can differ slightly from the reported estimate. The exported layout is intended for inspecting the quote; production supports require separate validation.

Measured locally through the AppImage wrapper: approximately 0.1 s and 52 MB peak child-process memory for the 102,504-triangle `Box 13mm diameter.stl` test model. These are sample measurements, not latency limits.

For layer archives:

```python
from pathlib import Path
from slicer_engine import DragonfruitSlicer  # also available as DragonfruitSlicerSLA
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)

slicer = DragonfruitSlicer(
    slicer_settings=DragonfruitSlicerSettings(
        slicer_path=Path("/opt/dragonfruit/dragonfruit-cli"),
    )
)

async def slice_resin():
    result = await slicer.slice(
        Path("model.stl"),
        settings=DragonfruitSliceSettings(
            output=Path("model.nanodlp"),
            layer_height=0.05,
            build_width_mm=218,
            build_depth_mm=122,
            source_width_px=1920,
            source_height_px=1080,
            anti_aliasing="4x",
            mirror_x=True,
        ),
    )
    print(result.output_file, result.layers, result.slice_time)
    info = await slicer.info(Path("model.stl"))
    print(info[0].volume, info[0].size_z)
    await slicer.preview_layer(
        result.output_file, layer=1, output_file_path=Path("layer1.png")
    )
```

`DragonfruitSlicer()` uses the bundled `Dragonfruit-CLI-2.1.0-x86_64.AppImage`, falling back to `dragonfruit-cli` on `PATH` if absent. Set `slicer_path` explicitly to override it. `estimate()` requires the AppImage's native extension. AppImages run through extract-and-run, so the wrapper does not require FUSE. Both `slice()` and `export_project()` accept exactly one binary STL file or a raw `positions.bin`; `info()` accepts multiple inputs. The wrapper uses the Rust CLI, with the input's existing geometry and placement. Scene editing and DragonFruit GUI tree supports use the separate TypeScript application; the quote path uses the bundled native columns estimator.

The engine extends `BaseSlicer`, `BaseModelValidator`, `BaseModelInfo`, and `BaseProjectExporter`. Slicing options inherit `BaseSlicerSchema` serialization and use `generate_cli_args_for_slicer`; commands run through the existing `run_exec`. The quote path validates its input with Pydantic and the native estimator, retaining one process call.

Without `output`, each slice writes a unique `.nanodlp` file in the system temporary directory; the caller owns that file. Other output extensions require the corresponding encoders in the installed CLI. `slice_time` is processing time, not estimated print time. The result also includes `layers_per_second` and `perf` metrics.

`DragonfruitSliceSettings(job=Path("job.json"), output=Path("model.nanodlp"))` passes a complete native job to `--job`. It cannot be combined with other slicing settings. Otherwise, unset settings use CLI defaults. Available settings include the build plate dimensions, raster resolution, PNG compression, anti-aliasing, mirroring, and a metadata dictionary in `metadata_json`.

Without a `job`, slicing requires `min_z=0`; elevated or negative-Z geometry is rejected before slicing. For an elevated model, pass a job whose layer count covers its height above the build plate. The wrapper preserves input coordinates.

`preview_layer()` extracts a PNG from a `.nanodlp` ZIP archive; layer numbers start at 1. `export_project(..., output_file_path=Path("model.3mf"))` requires a CLI build containing [`mesh export-3mf`](https://github.com/Open-Resin-Alliance/DragonFruit/blob/main/rust/dragonfruit-cli/src/main.rs). CLI failures raise `DragonfruitSlicerError` with the exit code and diagnostics.

The standalone AppImage is `src/slicer_engine/resources/bin/Dragonfruit-CLI-2.1.0-x86_64.AppImage`:

```bash
./src/slicer_engine/resources/bin/Dragonfruit-CLI-2.1.0-x86_64.AppImage --appimage-extract-and-run info
uv run pytest src/tests/integration/engines/test_dragonfruit_slicer.py -o addopts=-ra
```

To package an existing DragonFruit CLI 2.1.0 binary:

```bash
bash build_dragonfruit_appimage.sh /absolute/path/to/dragonfruit-cli
```

The packaging script constructs the AppDir from scratch; it does not need an existing AppImage. It verifies a pinned appimagetool 1.9.1 download and reuses that release's embedded runtime. The icon and license come from a pinned upstream revision and their SHA-256 hashes are verified. It bundles the native CLI, `libgcc_s`, the icon and license, and writes a SHA-256 sidecar. The core CLI was built from DragonFruit commit `8b551788384b3dd55aec1ea15701185d970bcc8b`. Build the core CLI using the upstream [CLI instructions](https://dragonfruit-slicer.com/docs/reference/cli/). To rebuild the native estimate extension and AppImage, run `bash build_dragonfruit_estimator.sh` with Git, a C compiler, Rust 1.97.0 and Node.js available. Source dependencies are pinned to that commit and its Cargo lockfile; `DRAGONFRUIT_SOURCE_DIR` can select an existing checkout. Node.js and Rust are build tools only. The extension source and its hash are included inside the AppImage.

The native integration tests check material and time estimates, support geometry, nonzero-Z handling, layer PNGs, preview extraction and 3MF export. `DRAGONFRUIT_CLI=/absolute/path/to/another/dragonfruit-cli` selects an explicit test binary; an invalid explicit path fails. CI uses the bundled AppImage.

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

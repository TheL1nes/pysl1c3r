# slicer-engine

Synchronous Python wrappers for Prusa FDM/SLA and Orca FDM through pybind11, and DragonFruit SLA through PyO3. Operations run in the Python process without AppImages, CLI subprocesses or UVTools.

```python
from pathlib import Path
from slicer_engine import PrusaSlicer

slicer = PrusaSlicer()
model = Path("model.stl")
info = slicer.info(model)
estimate = slicer.estimate(model)
result = slicer.slice(model)
project = slicer.export_project(model, output_file_path=Path("project.3mf"))
```

Wrappers delegate to `slicer`, `model_info` and `project_exporter`. They retain the shared base classes, generic settings/result types and validation through `BaseSlicer.slice → _before_slice → _slice`. Prusa keeps separate `common`, `fdm` and `sla` components.

Settings retain the existing profiles and grouped overrides. Their optional `options` field accepts the explicit `PrintOptions` model from `slicer_engine.schemas.engines.prusa_slicer.input` or `orca_slicer.input`. These models describe the native configuration registry; they contain no CLI commands. `slice()` returns a typed `SliceResult` containing the output path, estimate and resolved native settings.

`estimate()` calculates toolpaths or SLA geometry and supports without writing G-code or a print archive. It returns total, model and support usage in grams and ml, and print time as `timedelta`. SLA support usage includes the pad. FDM totals can include skirts, brims and purging. Multiple input files form one scene.

STL, OBJ, 3MF and STEP are supported. Prusa's `merge` and Orca's `arrange` use upstream placement functions. Other supported transforms include scaling, rotations and placement on the bed; unsupported transforms raise an error. Native calculations release the GIL. `threads` controls parallelism; `release_memory` releases reusable allocator buffers after a job.

## Structure

Python code and binding `.so`/`.pyi` files live in `src/slicer_engine`, C++ and Rust in `src/native`, and tests in `src/tests`. Build and test scripts live in `scripts`. The project remains one `slicer-engine` distribution.

## Build and test

Building requires Python 3.12, CMake, Ninja, a C++17 compiler, Rust 1.97.0 and the native development dependencies listed in `Dockerfile.ci`. The build script prepares pinned upstream checkouts and dependencies, then invokes CMake to compile the bindings. Builds omit GUI and localization dependencies while preserving STEP support.

```bash
bash scripts/build_wheel.sh dist
bash scripts/build_local_tests.sh dist/slicer_engine-0.6.0-cp312-cp312-linux_x86_64.whl
bash scripts/run_local_tests.sh
```

`CMAKE_BUILD_PARALLEL_LEVEL` defaults to one compiler job. Existing source checkouts and Prusa dependency installations can be selected with `SLICER_ENGINE_PRUSA_SOURCE`, `SLICER_ENGINE_ORCA_SOURCE` and `SLICER_ENGINE_PRUSA_DEPS_PREFIX`.

The Linux wheel targets x86_64, Python 3.12 and glibc 2.39 or newer. It includes native libraries and licenses; runtime installation needs no compiler. Tests cover native slicing and estimation, profiles, supports, Unicode STEP paths, 3MF export and recovery after failed jobs. Python coverage must reach 100%, excluding abstract declarations.

## DragonFruit SLA

`DragonfruitSlicer` uses native Rust libraries without Node.js or CLI subprocesses. It accepts binary STL and triangle position buffers (`.bin`). `DragonfruitSliceSettings` configures both `estimate` and `slice`; its `estimate` field contains resin timing, density and automatic support settings, while `job` configures rasterization and the output format. Explicit job dimensions and layer height apply to both operations.

```python
from slicer_engine import DragonfruitSlicer
from slicer_engine.schemas.engines.dragonfruit import DragonfruitSliceSettings, EstimateSettings

slicer = DragonfruitSlicer()
settings = DragonfruitSliceSettings(estimate=EstimateSettings(exposure_time_s=3))
estimate = slicer.estimate(model, settings=settings)
result = slicer.slice(model, settings=settings)
previews = slicer.preview_layers(result.output_path, range(1, 4))
```

Estimation generates column supports automatically and reports total, model and support usage in grams and ml. Print time uses configured exposure, waits and motion. `output_mesh=Path("supported.stl")` optionally exports the supported mesh. Models are centered and normalized in Z before slicing. Separate disconnected islands retain their own support contact. Native calls release the GIL.

The wheel includes the Rust extension and encoder licenses; no Rust toolchain is required at runtime. Vendored source provenance is recorded in `src/native/dragonfruit/core/SOURCES.json`.

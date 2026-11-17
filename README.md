# pysl1c3r

Synchronous Python wrappers for Prusa FDM/SLA and Orca FDM through pybind11, and DragonFruit SLA through PyO3. Slicing and estimation run in the Python process without AppImages or CLI subprocesses. An optional in-process UVTools integration reads and modifies supported SLA archives.

For the distribution and import rename in 0.7.0, see [the migration guide](docs/migration-0.7.0.md).

```python
from pathlib import Path
from pysl1c3r import PrusaSlicer

slicer = PrusaSlicer()
model = Path("model.stl")
info = slicer.info(model)
estimate = slicer.estimate(model)
result = slicer.slice(model)
project = slicer.export_project(model, output_file_path=Path("project.3mf"))
```

Project export rejects an output that refers to an input file, including through links. A different existing output file can still be replaced.

Wrappers delegate to `slicer`, `model_info` and `project_exporter`. They retain the shared base classes, generic settings/result types and validation through `BaseSlicer.slice → _before_slice → _slice`. Prusa keeps separate `common`, `fdm` and `sla` components.

Settings retain the existing profiles and grouped overrides. Their optional `options` field accepts the explicit `PrintOptions` model from `pysl1c3r.schemas.engines.prusa_slicer.input` or `orca_slicer.input`. These models describe the native configuration registry; they contain no CLI commands. `slice()` returns a typed `SliceResult` containing the output path, estimate and resolved native settings.

Settings are applied in this order: native defaults, selected profiles, instance overrides, then explicitly supplied call overrides. Within either override layer, flat `options` take precedence over grouped options. A call's profile selectors replace the instance selectors; Orca selectors must belong to the instance's profile family. Partial groups preserve their other instance fields. An omitted field or an optional `None` inherits the earlier value; explicit `False` and `0` override it when the field accepts them. Lists replace the entire earlier list. A `None` element inside a native nullable list retains its upstream meaning (`nil`). Native option defaults are not applied over a selected profile unless explicitly supplied. Caller settings are not mutated.

Prusa SLA's `branching` support strategy uses a locally seeded random sampler, independent of the process-wide C random state. Its sampled points can differ from upstream PrusaSlicer, and identical results across platforms or all models are not guaranteed; see [the comparison](docs/prusa-2.9.7-estimate-comparison.md) for the tested case.

OrcaSlicer 2.5.1 provides a CORE One 0.4 mm nozzle profile with Prusament PLA and a 0.20 mm SPEED process:

```python
from pathlib import Path

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerPrusaSlicerSettings

engine = OrcaSlicer(
    slicer_settings=OrcaSlicerPrusaSlicerSettings(
        printer="Prusa CORE One 0.4 nozzle",
        process="0.20mm SPEED @CORE One 0.4",
        filaments=["Prusament PLA @CORE One"],
    )
)
estimate = engine.estimate(Path("model.stl"))
```

These are OrcaSlicer's profiles. PrusaSlicer identifies CORE One and CORE One+ together, but the Orca profile does not establish exact equivalence to Prusa's profile. Prusa, Bambu Lab and Elegoo presets from the pinned Orca source are resolved with `scripts/orcaslicer/generate_profiles <source>/resources/profiles --vendor Prusa`, `--vendor BBL` or `--vendor Elegoo`. The earlier `generate_prusa_profiles` command remains available. Existing names still available upstream, including Bambu profiles moved to Orca's filament library, use the Orca 2.5.1 values. Names no longer available upstream retain their earlier settings.

PrusaSlicer's manufacturer profiles for CORE One/One+ are available separately:

```python
from pathlib import Path

from pysl1c3r import PrusaSlicer
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSlicerSettings

engine = PrusaSlicer(
    slicer_settings=PSFDMSlicerSettings(
        printer_profile="Prusa CORE One 0.4 nozzle",
        print_profile="0.20mm SPEED @COREONE 0.4",
        material_profile="Prusament PLA @COREONE",
    )
)
estimate = engine.estimate(Path("model.stl"))
```

These three files are generated from the pinned PrusaSlicer 2.9.7 `PrusaResearch.ini` using its native `PresetBundle` loader. Regenerate them and the bundled Prusa profile-name types with `python scripts/prusaslicer/generate_core_one_profiles <prusa-source> <prusa-ninja-build>`. The generator checks the manufacturer bundle's checksum. See [the profile comparison](docs/core-one-profile-comparison.md) for source provenance and the tested upstream result.

The upstream CORE One L 0.6 mm machine preset points to a process and filament that the native compatibility check rejects for that printer. Use `validate_configuration()` on a selected profile combination before slicing.

For Orca, the corresponding CORE One preset and Prusament PLA can be selected with an explicit High Temp Plate:

```python
from pathlib import Path

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerPrusaSlicerSettings
from pysl1c3r.schemas.engines.orca_slicer.profiles import core_one_prusament_pla

engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
estimate = engine.estimate(Path("model.stl"), settings=core_one_prusament_pla())
```

The helper uses Orca's 0.4 mm printer, 0.20 mm SPEED process and Prusament PLA presets. High Temp Plate selects their 60 °C bed setting; choose a different plate explicitly when needed. When complete Orca presets are selected without a bed type, the wrapper uses Orca's default for the printer and its model metadata. An explicit `curr_bed_type` takes precedence. Orca's profile and estimate are not identical to PrusaSlicer's; see [the comparison](docs/core-one-profile-comparison.md).

For Orca, each selected filament profile supplies the corresponding material slot in the order given by `filaments`. `estimate.filaments` reports total, model, support, flush and wipe-tower consumption for each used slot, with zero-based `extruder` indices. Other auxiliary extrusion remains included in the total. Project material assignments are not yet reported by this interface.

Orca uses `filament_colour` to size painted-material segmentation. If fewer colors than filament slots are supplied, the first color fills the missing entries; these visual defaults do not change filament profiles. An empty color list is rejected.

Orca settings can assign a filament profile to an object or one of its parts:

```python
from pathlib import Path

from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import OrcaMaterialAssignment
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    FilamentPropertiesOptions,
    OrcaSlicerFilamentOptions,
)

settings = OrcaSlicerBBLSliceSettings(
    plate_id=1,
    printer="Bambu Lab P1P 0.4 nozzle",
    process="0.20mm Standard @BBL P1P",
    filaments=["Generic PLA @BBL P1P", "Bambu PLA Basic @BBL P1P"],
    slot_filament_options=[
        None,
        OrcaSlicerFilamentOptions(
            filament_properties=FilamentPropertiesOptions(filament_density=[1.24])
        ),
    ],
    options=PrintOptions(
        filament_colour=["#FFFFFF", "#000000"],
        enable_prime_tower=True,
        wipe_tower_x=[15.0],
        wipe_tower_y=[150.0],
        flush_volumes_matrix=[0, 280, 280, 0],
    ),
    material_assignments=[
        OrcaMaterialAssignment(object_index=0, filament_slot=1),
        OrcaMaterialAssignment(object_index=0, part_index=0, filament_slot=2),
    ],
)
estimate = OrcaSlicer().estimate(Path("project.3mf"), settings=settings)
```

Object and part indices are zero-based in Orca's loaded model after plate selection; filament slots are one-based in `filaments`. `list_preview_objects` exposes object indices and each object's part indices, names and roles for the same file and plate. Object assignments apply to all parts; explicit part assignments override them. Painted material regions remain governed by the project's paint. The input file is unchanged. Invalid or duplicate assignments raise `InvalidSlicerSettingsError`.

`slot_filament_options` follows the order of `filaments`, with `None` leaving a slot unchanged. It must have one entry per profile and requires a printer, process and filament profiles. List-valued options inside a slot must contain exactly one value. Common `filament_options` apply first; with multiple profiles, a list must contain either one shared value or one value per profile. Each slot's options override them. Setting the same field in `PrintOptions` and a slot override raises `InvalidSlicerSettingsError`. The density above is an example, not a measured value.

For Bambu- or Orca-compatible 3MF inputs, Orca uses the saved filament colors, purge matrix and purge multipliers when present. Explicit `PrintOptions` take precedence. When projects contain conflicting values, supply explicit options for those values. A matrix incompatible with the selected filament or nozzle count raises `InvalidSlicerSettingsError`. A multi-color project without a matrix, or changing its colors, requires an explicit matrix; this wrapper does not calculate one from colors. Other project settings are not imported automatically.

Filament selections in the process preset and `PrintOptions`, including support and interface filaments, must refer to an available slot; zero uses Orca's default. When `filament_diameter` is explicitly set, its length determines the slot count; otherwise the configured filament profiles determine it. Model validation checks object and part assignments, painted regions, layer ranges and feature-specific selections after applying overrides. Modifier settings are checked when their bounding boxes overlap a model part; overlapping boxes do not guarantee that the meshes intersect.

The purge matrix is row-major, with one row and column per filament slot; the example volumes are illustrative and must be chosen for the materials and printer. Purge volumes and multipliers must be finite and non-negative. Choose a tower position that fits the plate and avoids the model; Orca 2.5 checks the tower footprint. These settings configure slicing slots and tool changes. Physical AMS slot mapping and printer connections are not configured by this API.

The Orca presets also include `Prusa CORE One MMU3 0.4 nozzle`, `0.20mm SPEED @COREONE0.4 + MMU3` and `Prusament PLA @CORE One`. A two-material assignment with these presets produces MMU tool changes and a wipe tower. In the tested configuration, the separate `flush_material_*` values are zero while `wipe_tower_material_*` includes material extruded on the tower; the latter is not limited to purge material. These are Orca presets, not a claim of equivalence to Prusa's profile or a physical printer test.

For a multi-plate 3MF, set the one-based `plate_id` in Orca or Prusa FDM/SLA slice settings to estimate or slice one plate; the returned result carries that ID. Run one call per plate for individual results. Orca requires a project with resolvable plate references. Prusa uses its native virtual-bed layout and the configured bed shape. Plate selection requires a single 3MF input, and arranging a selected Prusa plate is unsupported.

Dragonfruit applies instance settings, explicitly supplied `estimate` fields, then explicitly supplied job dimensions and layer height. Job defaults do not override instance settings. A job's material timing metadata is derived from those effective estimate settings.

`estimate()` calculates toolpaths or SLA geometry and supports without writing G-code or a print archive. It returns total, model and support usage in grams and ml, and print time in seconds. SLA support usage includes the pad. FDM totals can include skirts, brims and purging. Multiple input files form one scene.

`estimate()` returns `PrusaEstimateResult`, `OrcaEstimateResult` or `DragonfruitEstimateResult`. Existing consumption and print-time fields remain at the root. Each result also exposes `calculation_time` in seconds and typed `settings`: Prusa/Orca `PrintOptions` or Dragonfruit `EstimateSettings`. The time measures the native job and excludes Python validation and result conversion. Prusa and Orca settings are the resolved global configuration returned by the native backend; retain the source project and transform requests separately for per-object overrides and placement. Dragonfruit settings record the effective configuration passed to its estimator. Plate estimates retain these fields and their `plate_id`. Full slice results continue to carry settings and calculation time outside their material estimate. Use `estimate.model_dump_json(exclude={"settings"})` for a statistics-only JSON payload.

Volumes use ml (= cm³); geometry coordinates use mm. Weights use the configured material density. Weight and time fields are required and nonnegative; volumes may be `None` if unknown. Estimate and calculation times are expressed in seconds. FDM model plus support usage can be less than the total because auxiliary extrusion is included only in the total. Dragonfruit totals equal model plus supports. Estimates predict slicer behavior; physical consumption and printer time require measurements.

STL, OBJ, 3MF and STEP are supported. Prusa's `merge` and Orca's `arrange` use upstream placement functions. Other supported transforms include scaling, rotations and placement on the bed; unsupported transforms raise an error. Native calculations release the GIL. Prusa and Orca use `threads` for their TBB task arena; `release_memory` releases reusable allocator buffers after a native job, including when it fails. Dragonfruit uses `threads` for support generation and its slicing pool, but archive encoders may create additional workers, so it is not a process-wide thread limit.

Automatic arrangement must fit within the configured physical build volume. If it requires a virtual bed or cannot arrange a printable object, estimation and slicing raise `BuildPlateExceededError` before writing output. Individual placement and height errors include the object name when available. Arrangement for an explicitly selected Prusa project plate is not supported.

Prusa and Orca accept `TransformOptions(center=(x, y))` to place the scene’s XY bounding-box center at explicit bed coordinates in millimeters. Centering runs after rotations and optional arrangement; an out-of-bounds result raises `BuildPlateExceededError`. Without this option, existing automatic placement is unchanged. Build-volume and model-configuration validation use the same center, although build-volume validation still rejects arrangement. G-code coordinates may include the printer’s extruder offset.

Orca arrangement keeps the current object rotation by default. Set `TransformOptions(arrange=1, allow_rotations=True)` to let Orca rotate objects on the bed while arranging them. This is separate from automatic orientation.

Orca's `TransformOptions(orient=1, rotate=45)` uses its native automatic orientation, then rotates 45° around Z and centers the result on the bed when arrangement is disabled. The upstream orientation itself places each oriented object on the bed, even if `ensure_on_bed` is disabled.

For use with Dragonfruit, prepare a single STL or STEP model without slicing or writing G-code:

```python
prepared = OrcaSlicer().prepare_mesh(model, output_file_path=path, rotate_z=45)
estimate = DragonfruitSlicer().estimate(prepared.output_path)
```

The output is a new binary STL, centered at XY zero and placed on Z zero. `prepared.geometry` gives its bounds in millimeters and `prepared.transform` is a row-major homogeneous 4×4 matrix mapping source coordinates to the output. Existing output files are not overwritten. Preparation currently accepts one object with one volume and one instance; source colors and materials are not represented in STL.

`OrcaSlicer().preview_model(model, settings=ModelPreviewSettings(...))` renders model geometry as PNG without slicing. Import `ModelPreviewSettings` from `pysl1c3r.schemas.engines.model_preview` to choose image size, an isometric or top view and an RGBA background. For supported multi-plate 3MF projects, `plate_id` selects a one-based plate. `list_preview_objects(model, plate_id=...)` lists Orca's loaded objects and instance counts; use their zero-based `object_index` and an optional zero-based `instance_index` in preview settings. These indices refer to Orca's loaded model for the same file and plate, not to 3MF resource IDs. The result records the selection, identifies the image as generated and reports that material colors are not rendered. STL, OBJ, 3MF and STEP are supported. Project colors and paint are not reproduced.

Previewing checks that the model can be read, but does not require the minimum volume used by slicing validation. An image of an open or very small mesh does not indicate that it is printable.

## Structure

Python code and binding `.so`/`.pyi` files live in `src/pysl1c3r`, C++ and Rust in `src/native`, and tests in `src/tests`. Build and test scripts live in `scripts`. The project remains one `pysl1c3r` distribution.

## Build and test

Building requires Python 3.12, CMake 3.25 or newer, Ninja, a C++17 compiler, Rust 1.97.0 or newer, and uv. Native development dependencies are installed with `scripts/install_build_dependencies.sh` (Homebrew on macOS, apt as root on Ubuntu 24.04). On macOS, install Xcode Command Line Tools first with `xcode-select --install`. The build script prepares pinned upstream checkouts and dependencies, then invokes CMake to compile the bindings. Builds disable GUI and localization targets while preserving STEP support. OpenCV is excluded: Orca uses it for GUI color quantization. Build, tests and runtime do not require Docker.

The Prusa backend uses PrusaSlicer 2.9.7. Its SLA estimate calculates material and time statistics without rasterizing layers.

A full source build prepares the UVTools bundle along with the slicer backends:

```bash
bash scripts/build_wheel.sh dist
bash scripts/run_local_tests.sh dist/*.whl
```

A direct `pip install` from the source archive does not prepare the pinned upstream checkouts or native dependencies. Extract the archive and use `scripts/build_wheel.sh`, or install a wheel for a supported platform. The full test suite requires a repository checkout: the source archive omits the large raw model fixtures. Set `SLICER_ENGINE_UVTOOLS_BUNDLE` to reuse an existing bundle. Backend-specific CI builds remain separate and do not require it.

`CMAKE_BUILD_PARALLEL_LEVEL` defaults to one compiler job. Existing source checkouts and Prusa dependency installations can be selected with `SLICER_ENGINE_PRUSA_SOURCE`, `SLICER_ENGINE_ORCA_SOURCE` and `SLICER_ENGINE_PRUSA_DEPS_PREFIX`. Use a fresh `SLICER_ENGINE_BUILD_DIRECTORY` when changing dependency prefixes because CMake caches library paths. macOS builds reject Prusa and Orca bindings that do not link the required shared math libraries.

For a native C++ build, the script checks each upstream checkout before and after compilation. It accepts the pinned revision with the repository's patches, including a partially patched checkout, and rejects other modified or untracked files, including ignored files. It does not modify the checkout. This check does not verify the origin or build inputs of a prebuilt native artifact.

The Orca backend uses OrcaSlicer 2.5.1. It builds Eigen 5, Draco, CGAL 6 and Expat 2.10 in a separate prefix so that they do not replace Prusa's dependencies; set `SLICER_ENGINE_ORCA_DEPS_PREFIX` to reuse an existing installation. The headless backend supports STEP import but does not include the GUI design workspace or GUI texture-to-filament conversion; GLB, glTF and FBX import is unavailable. Its placement checks treat collision volumes conservatively in XY, including volumes above the bed.

On Linux, native builds use `dpkg-query` to associate each bundled shared library with its installed package and include its copyright file and the system's common license texts. On macOS, builds use delocate to identify external libraries and include the license files from their Homebrew formulae. For libraries outside Homebrew, set `SLICER_ENGINE_MACOS_NOTICES` to a directory containing a subdirectory named after each library, with the license and required notices for its exact version. The build fails when notices are missing or a library cannot be matched. This does not cover statically linked dependencies; their license review remains separate.

Regular CI downloads four native archives from GitLab Package Registry, packages them with the current Python sources, and tests one wheel without a C++ or Rust compiler. The manual `native-build` matrix has independent Prusa, Orca and Dragonfruit jobs. Prusa builds FDM and SLA together; Dragonfruit skips C++ slicer checkouts and SDK dependencies. Each artifact key tracks its backend's sources, patches, build inputs and Python/platform ABI. Common C++ interface changes invalidate Prusa and Orca; an Orca patch changes only Orca's key. Orca also tracks Prusa's dependency-recipe revision because its SDK bootstrap reuses those recipes. Python-only edits reuse all four archives. UVTools has its own `native-build-uvtools` job and archive.

If an artifact is missing, run its `native-build` matrix job, then retry `test`. Native archives remain available independently of expiring job artifacts. Shared dependency files must have identical contents across archives; combining conflicting libraries fails instead of overwriting them.

Run a branch pipeline with `SLICER_ENGINE_RELEASE_REHEARSAL=1` to exercise release-package transfer without publishing to Nexus. Both platform test jobs upload their tested distributions to the pipeline-specific GitLab Generic Registry package. Release and rehearsal pipelines also generate a Dragonfruit source bundle with its locked Cargo dependencies in that package. The `release` job downloads these files, verifies SHA-256 values from the manifests and runs `twine check` on the Python distributions; it skips the publication command in rehearsal mode. The Dragonfruit bundle is separate from the Python distributions and does not cover the other native backends.

Select a local build with `SLICER_ENGINE_BACKEND=prusa bash scripts/build_wheel.sh dist` (or `orca` / `dragonfruit`; the default builds all three). `python scripts/native_artifacts.py pack prusa path/to/built.whl prusa.tar.gz` extracts one backend's libraries and licenses. `python scripts/native_artifacts.py key all` prints the four artifact versions. In CI, `download all path/to/native` assembles the matching archives; set `SLICER_ENGINE_NATIVE_DIRECTORY` to that directory before building the final wheel. Python modules and type stubs always come from the current checkout.

The tested Linux wheel targets x86_64, Python 3.12 and glibc 2.39 or newer. The macOS build targets the host architecture (Apple Silicon or Intel) and uses the host macOS major version as its default deployment target; override `MACOSX_DEPLOYMENT_TARGET` to request an older compatible version. It builds pinned native dependencies, including shared GMP, MPFR and NLopt, and uses delocate to bundle external dylibs. An explicitly supplied dependency prefix must also provide these shared libraries and their notices. Wheels include native libraries and licenses; runtime installation needs no compiler or Homebrew. Installed-wheel tests have passed on macOS 27 arm64 with Python 3.12. Intel and earlier macOS versions remain unverified for this candidate. Windows is currently outside the supported build scope.

Follow the [macOS validation task](docs/macos-validation.md) for the `macos` ARM64 runner and local troubleshooting commands. The manual `native-build-macos-arm64` matrix publishes Prusa, Orca and Dragonfruit archives; `native-build-uvtools-macos-arm64` publishes the fourth. `test-macos-arm64` assembles and tests a wheel from Registry. Tag pipelines require the macOS test to succeed before publication. The 0.7.0 changes remain unmerged and unpublished; package and license acceptance is still tracked separately. Record Apple Silicon and Intel results separately. Wrapper release acceptance covers API behavior, agreement with the native backends and package installation; physical-print calibration is outside that scope.

Tests run against the installed wheel in an isolated environment and cover native slicing and estimation, profiles, supports, Unicode STEP paths, 3MF export and recovery after failed jobs. Python coverage must reach 100%, excluding abstract declarations.

Compare estimates with a reference slicer's full G-code or SL1 export using `scripts/compare_upstream.py`:

```bash
python scripts/compare_upstream.py --engine prusa-fdm --executable /path/to/prusa-slicer \
  --output build/comparison src/tests/test_data/raw_data/fdm_stls/CaliCat_Platform.stl
```

Other engines are `prusa-sla` and `orca`; `--supports` enables automatic supports (and the SLA pad). The script uses the wrapper's default profiles, sets two native threads, and matches placement without automatic rotations. For Orca, it translates a copy of the STL to the configured bed center and supplies that same copy to both engines. Prusa receives an explicit bed center. SLA rasterization uses 256×256 pixels in the reference export. Results include file/profile hashes, the reference command, signed differences and fixed tolerances: 0.0051 g/ml and 1.01 s for FDM footer rounding, 0.00001 g/ml/s for SLA archive statistics. A difference outside tolerance returns exit code 1. The script compares total usage and time; file statistics do not independently expose model/support role weights. `--command-prefix` can run the executable in an existing reference environment. See [the 0.6.1 comparison report](docs/upstream-comparison-0.6.1.md).

Match the reference CPU budget as well. On Linux, append `taskset -c CPU_A,CPU_B` to the command prefix, selecting two CPUs available to the job. When using Docker for the reference, place `taskset` after the image name. Unrestricted CLI runs produced different support geometry on two corpus models even with identical profiles; the report records the controlled runs and those observations. This comparison does not establish invariance across thread counts.

To measure repeated estimates on real models, run each backend in its own process:

```bash
uv run --no-sync python scripts/benchmark_runtime.py --engine prusa-sla --repeat 30 --output measurements.jsonl path/to/model.stl
```

The script requires the built wheel and development dependencies. Use `--output measurements.jsonl` to write JSON Lines to a new file separately from native slicer logs, which can appear on stdout; the script does not overwrite an existing file. Records contain platform, architecture, Python and installed distribution version, wall time, process CPU time, RSS before/after each job and the process-wide peak RSS, in MiB. The distribution version is null if package metadata is unavailable. `--build-label` records a revision or other identifier for the build being measured; the installed distribution version alone does not identify an overlaid local build. `cold` marks the first estimate in the process, while `process_age_s` records its age at the start of each job. Wall and CPU times exclude Python startup, imports and engine construction. Failed estimates record `error` and a null `estimate`; subsequent jobs still run, and the script exits nonzero if any job failed. Choose `prusa-fdm`, `prusa-sla`, `orca` or `dragonfruit`, and pass multiple models to alternate workloads. `--no-release-memory` disables the Prusa/Orca allocator cleanup for comparison. Run without other compute-heavy workloads when comparing timings. Native libraries release the GIL, but calls within each C++ backend are serialized to protect upstream global state. Do not mutate an engine's settings while calls use them. A Python timeout only stops waiting; it does not stop a running native call or remove its outputs. For a hard timeout or memory limit, the application must own and terminate a separate worker process.

## Errors

Malformed or unreadable models raise `ModelReadError`. Failures during native estimation, slicing and preview raise `NativeSlicerError`; native project-export failures raise `Export3MFError`. These exceptions inherit `BaseSlicerError`, expose the native message in `detail`, and retain the original exception in `__cause__`. Import them from `pysl1c3r.core`.

Orca project export checks the generated archive and project structure before replacing the destination. If export or validation fails, an existing destination is preserved.

Orca raises `GCodeTemplateError` for invalid G-code templates and `SlicingObjectsError` when its native backend reports errors for one or more objects. Both retain the detailed native messages.

Input validation remains separate: `slice` and `estimate` raise `FileNotFoundError` for missing files, `ValueError` for unsupported formats or an empty file list, and `ModelToSmallError` for negligible model volume. Pydantic settings validation raises `ValidationError`; unsupported transforms raise `ValueError`. A native failure does not make the engine instance unusable.

## G-code layer previews

`read_gcode_thumbnails(path)` from `pysl1c3r.utils.gcode_thumbnail` reads embedded Prusa and Orca G-code thumbnails without slicing. Each `GCodeThumbnail` contains the original image bytes, dimensions, format (`PNG`, `JPEG` or `QOI`) and `source="embedded"`. No thumbnail returns an empty list. Unsupported thumbnail formats and malformed blocks raise `ValueError`; each encoded image is limited to 16 MiB and the combined encoded images to 64 MiB. These images are stored previews and are not verified against the current model or toolpaths.

```python
from pathlib import Path
from pysl1c3r.utils.gcode import render_gcode_layer

png = render_gcode_layer(Path("print.gcode"), layer=0, width=512, height=512)
Path("layer.png").write_bytes(png)
```

Layers are zero-based. Extrusion colors distinguish tool indices; travel moves are gray. Colors do not identify actual filament colors. The parser reads the entire G-code file and recognizes Prusa and Orca layer markers. Without recognizable layer markers, moves are assigned to layer zero. An empty or missing layer raises `ValueError`.

## 3MF inspection

`inspect_3mf_structure(Path("project.3mf"))` from `pysl1c3r.utils.project_3mf` reads objects, instances, component transforms and available printer, material and preview metadata without slicing. For Bambu-compatible projects, plate references identify their corresponding build items when they can be resolved. Prusa projects do not currently expose plate assignments through this inspection API. `read_3mf_preview(project, preview)` from `pysl1c3r.utils.project_3mf_preview` reads a reported embedded image.

```python
from pathlib import Path

from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf_preview import read_3mf_preview

project = inspect_3mf_structure(Path("project.3mf"))
for printer in project.printers:
    print(printer.source, printer.model, printer.profile)
for slot in project.material_slots or []:
    print(slot.source, slot.slot, slot.material, slot.color)
for preview in project.previews:
    image_bytes = read_3mf_preview(project, preview)
    print(preview.scope, preview.format, len(image_bytes))
for estimate in project.saved_estimates or []:
    print(estimate.plate_id, estimate.estimated_print_time, estimate.material_g)
```

Material slots come from slicer project settings; their `source` identifies which slicer's metadata supplied them. Missing slot values remain `None`. Standard 3MF base materials and color groups describe visual properties and do not establish filament assignments. Declared extruders appear separately on object and part metadata. Saved estimates currently come from Bambu-compatible slice information and are stored values, not new calculations; `None` means that supported saved information was absent.

For a Prusa project, `PrusaSlicer().plate_objects(Path("project.3mf"), plate_id=1)` uses Prusa's own plate selection to return the names and printable instance counts on a one-based plate without slicing. `PrusaSlicerSLA` provides the same method. Pass slice settings when the project needs a different printer profile or bed shape; the explicit `plate_id` selects the plate. Names are Prusa's loaded object names and are not 3MF resource identifiers.

Inspection rejects unsafe archive paths, duplicate entries, DTDs and invalid model references. Referenced model XML is limited to 512 MiB total after decompression; retained model structure and component expansion have separate limits. Mesh vertices and triangles are streamed rather than retained by structure inspection. Inspection does not verify mesh printability; use geometry validation separately.
## 3MF triangle properties

`inspect_3mf_structure(path)` in `pysl1c3r.utils.project_3mf` reads the project structure, including each object's 3MF type. The default is `model`; `other` must not be assumed to be printable geometry. Slicer-specific part metadata separately identifies roles such as modifiers. `iter_3mf_triangle_properties(project, model_path)` in `pysl1c3r.utils.project_3mf_triangles` streams explicit triangle properties, including Bambu color, support and seam paint and Prusa multimaterial, support, seam and fuzzy-skin paint. Paint values are the source's serialized strings; they are not decoded into colors or material assignments. Both variants are retained if a triangle contains both. Pass `include_unassigned=True` to include triangles without these properties.

The inspector rejects duplicate metadata keys within an object, part, plate or plate instance, as well as duplicate keys and non-standard numeric constants in Bambu project JSON.

Across the root model and referenced model files, inspection permits at most 100,000 retained XML structure elements and 16 Mi characters of retained text. Mesh vertices and triangles are streamed rather than retained for structure inspection. Each referenced model is counted once, even when used by multiple components. These limits and the 512 MiB referenced model XML limit do not bound processing time or the size of files disconnected from the inspected graph.

Each resolved `placed_object` carries `component_indices`: zero-based indices into each parent object's component list, from the build item to the placed object. The tuple is empty for a direct mesh. It distinguishes separate uses of the same mesh and can be matched to Bambu part references.

`Project3MFPart.volume_matrix` preserves the optional 4×4 row-major matrix stored in Prusa or Bambu part metadata. It is distinct from the 3MF component and build transforms; consumers should not apply it a second time to geometry that is already positioned in the model.

`Project3MFPart.kind` retains the original subtype or volume type; `role` identifies known model, negative, modifier, support-enforcer and support-blocker roles across Prusa and Bambu, including Prusa's legacy modifier flag. Unknown or absent roles remain `None` instead of being treated as printable parts.

## 3MF normalization

`normalize_3mf_for_prusa(source, output_file_path=...)` in `pysl1c3r.utils.project_3mf_normalize` converts Bambu projects with part metadata into a separate Prusa project. It retains component geometry, placement transforms, part roles and declared extruders. For up to nine fully mapped plates with a known bed shape, it converts their positions to Prusa's plate layout and returns `bed_shape_mm`. Use this bed shape in Prusa's print settings when selecting a plate. The result reports omitted source metadata and settings, unsupported plate assignments or plate names, material profiles and colors, previews and saved estimates when present. Standard 3MF object and triangle visual properties are omitted because PrusaSlicer ignores them; `property_losses` identifies the source objects and whether defaults or triangle overrides were lost. The destination must not already exist.

`result.project_setting_losses` lists keys omitted from the Bambu project settings. `result.metadata_losses` identifies source objects and parts whose keyed metadata was omitted, including the source volume matrix. These records list field names; values remain in the original file. `result.omitted_objects` lists resources in the inspected model graph that are not referenced by any build item. The inspector does not scan disconnected model files in the archive.

The converter preserves Bambu color, support and seam paint using Prusa-compatible triangle annotations, including subdivided paint on reflected components. Reflected paint may use a different subdivision encoding to preserve the same regions. Legacy Bambu-style part ranges on a single mesh are supported when they cover the mesh without gaps or overlaps. Complete material color, type, density and diameter vectors are written to the Prusa configuration. Project-wide layer heights, perimeter count and generator, solid shell counts and minimum thicknesses, and infill density are also converted when present. Object-level and per-part inner and outer wall, sparse and solid infill, and top-surface speed overrides are preserved. If a vector has missing values, or includes a color with an alpha channel, that vector is omitted and reported as a loss. It currently rejects incomplete or overlapping mesh part ranges, unresolved or unknown part roles, singular component transforms and non-printable build items. Material profiles are not converted, so verify the resulting project and apply the correct printer and material settings before slicing. Normalization is not a lossless round trip.

## STL geometry validation

```python
from pathlib import Path
from pysl1c3r.utils.geometry_validation import validate_stl_geometry

report = validate_stl_geometry(Path("model.stl"))
```

The report identifies open edges, edges shared by more than two faces, non-manifold vertices, inconsistent winding between neighboring faces, degenerate faces, disconnected components and self-intersections without slicing or changing the file. It checks self-intersections using PrusaSlicer's CGAL implementation when the mesh has manifold vertices and can be converted without dropping faces. Pass `check_self_intersections=False` to skip this potentially expensive check. Global orientation is checked only for a single closed, consistently wound, nondegenerate component without detected self-intersections and with a numerically distinguishable signed volume. Disconnected components are not checked when edges have more than two faces. Exact vertex matching is used; nearly coincident vertices are not merged.

STL data identified as binary by control bytes or by Prusa's format detection is rejected if its declared facet count does not match the file size. An unreadable STL raises an error instead of returning a geometry report. Prusa and Orca skip the vertex manifoldness check when an edge has more than two faces or the mesh contains degenerate faces.

`validate_model_geometry(Path("project.3mf"))` accepts STL, Dragonfruit triangle-position BIN, 3MF, OBJ and STEP. STL uses the Prusa mesh checker above. BIN checks edges, vertex manifoldness, winding, degenerate faces and disconnected components using Dragonfruit; orientation and self-intersections are reported as skipped. Vertex manifoldness is skipped if an edge has more than two faces. Each BIN triangle contains nine little-endian float32 coordinates. The other formats use model parts loaded by OrcaSlicer. STEP solids are triangulated by Orca before inspection; CAD topology is not validated and is listed among the skipped checks. The report identifies each loaded object and part by its index and name and records checks skipped for each mesh. It checks the parts' local meshes without applying instance transforms; it does not check intersections between parts or instances, modifier and negative volumes, or select a plate. Unreferenced resources that Orca does not load are not checked. 3MF archive structure is validated before loading; files the slicer cannot load are rejected. Pass `check_placed_surfaces=True` to test intersections between the surfaces of loaded, transformed instances. This can be expensive. The result is `None` if the test was not run or a mesh or transform cannot be checked. It does not detect complete containment without intersecting surfaces, account for modifiers, or select a plate; the report continues to list full inter-part intersection checking as skipped. A clean report does not establish printability.

`repair_stl_geometry(Path("model.stl"), output_path=Path("repaired.stl"))` explicitly applies Prusa's STL import repair and returns its repair counts together with validation reports from before and after repair. It creates a separate binary STL and refuses to overwrite an existing destination. Prusa may merge nearby edges, remove degenerate or unconnected facets and reverse faces; it does not fill holes. Check the returned findings and skipped checks before using the result.

Prusa FDM, Prusa SLA, Orca and Dragonfruit can check a model against the configured bed without slicing: `slicer.validate_build_volume(model, settings=settings)`. Prusa and Orca also check maximum height and can select a project plate; Orca checks excluded areas against the model's projection. Both apply the configured scale, rotations and `ensure_on_bed` setting before checking; Orca also supports auto-orientation. Dragonfruit checks width and depth including its support-base margin. When `max_print_height_mm` is set, it also checks model height plus support elevation, rounded up to complete layers; otherwise the report marks height as skipped. Estimation and slicing use the same limit. The returned report identifies the checks performed and skipped. Prusa and Orca reject arrangement in this check.

Prusa SLA checks that printable model geometry fits the configured display. After generating supports, estimation and slicing also reject support or pad geometry outside the display with `BuildPlateExceededError`, before writing an archive. Build-volume validation checks the model only; it does not generate supports.

Prusa FDM, Prusa SLA and Orca expose `slicer.validate_configuration(settings=settings)` to run their native configuration checks without slicing. The result contains typed errors, or `valid=True` when those checks pass. Prusa reports its first native configuration error; Orca reports each setting returned by its validator. Both check the selected profiles' declared compatibility, but not vendor compatibility. The result identifies skipped checks. These checks do not validate a model; use `validate_build_volume` separately for model dimensions.

`slicer.validate_model_configuration(*files, settings=settings)` additionally prepares the model, checks its build volume and runs the slicer's native print validation without generating toolpaths or archives. Orca's volume check includes excluded bed areas. It returns immediately if configuration checks fail. Mesh geometry checks remain separate and are listed as skipped in its result.

```python
from pathlib import Path

from pysl1c3r import PrusaSlicer
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions

settings = PSFDMSliceSettings(
    output=Path("."), options=PrintOptions(max_print_height=100)
)
report = PrusaSlicer().validate_model_configuration(
    Path("model.stl"), settings=settings
)
print(report.valid, report.errors, report.skipped)
```

For resin, use `PrusaSlicerSLA` and `PSSLASliceSettings`. A valid result only covers the checks performed; examine `skipped` and validate geometry separately.

Dragonfruit exposes the same methods using its native settings and build-plate checks. Build-volume validation checks maximum height when configured; configuration validation does not. Neither generates supports or checks layer count or manufacturer-profile compatibility. The result lists skipped checks.

The default Orca printer is `Bambu Lab X1 0.4 nozzle`, while the default `Bambu PLA Basic @BBL X1C` profile does not list that printer as compatible. Select a compatible printer or filament profile before relying on the configuration.

## SLA archives with UVTools

Wheels built with the experimental UVTools bundle expose archive operations through `pysl1c3r.engines.uvtools`:

```python
from pathlib import Path
from pysl1c3r.engines.uvtools import metadata, preview_layers

archive = Path("print.sl1")
info = metadata(archive)
images = preview_layers(archive, first=0, end=2)
```

Layer ranges are zero-based and exclude `end`. Metadata distinguishes UVTools estimates from stored estimates where available; zero does not establish that a value is known. The module also exposes thumbnails, diagnostics, conversion and explicit empty-layer removal. Conversion and repair write a separate file. The bundle includes its .NET runtime and calls UVTools in process. Linux bundles include ICU and OpenSSL's `libssl`; an incomplete or unloadable library raises `IcuRuntimeError` or `SslRuntimeError`, respectively. A compatible `libcrypto.so.3` remains required. An incompatible active .NET runtime or unavailable culture data raises `IncompatibleRuntimeError`. See [build instructions and limitations](docs/uvtools-prototype.md) for supported platforms, format-specific behavior and dependencies.

## DragonFruit SLA

`DragonfruitSlicer` uses native Rust libraries without Node.js or CLI subprocesses. It accepts binary STL and triangle position buffers (`.bin`). `DragonfruitSliceSettings` configures both `estimate` and `slice`; its `estimate` field contains resin timing, density and automatic support settings, while `job` configures rasterization and the output format. Explicit job dimensions and layer height apply to both operations. Printer helpers configure estimation and build volume, not raster dimensions or printer file compatibility; the job defaults to 640 × 480 pixels.

`info()` reports the number of edge-connected components and whether the closed mesh has manifold vertices. It does not check geometric self-intersections; meshes that are open or have inconsistent edge winding cannot provide the enclosed volume and raise an error.

CTB exports store estimated material and rounded print time. CTB estimates apply the same timing overrides without rasterizing the model. Legacy CTB versions reject unsupported waits and motion with `UnsupportedCtbTimingError`; other formats may handle timing overrides differently.

```python
from pysl1c3r import DragonfruitSlicer
from pysl1c3r.schemas.engines.dragonfruit import DragonfruitSliceSettings, EstimateSettings

slicer = DragonfruitSlicer()
settings = DragonfruitSliceSettings(estimate=EstimateSettings(exposure_time_s=3))
estimate = slicer.estimate(model, settings=settings)
result = slicer.slice(model, settings=settings)
previews = slicer.preview_layers(result.output_path, range(1, 4))
```

`preview_layers` returns PNG bytes keyed by one-based layer number, in the requested range order. Empty ranges return an empty mapping; zero or negative layer numbers raise `ValueError` and layers beyond the archive raise `LayerPreviewError`. The Dragonfruit decoder supports `.ctb`, `.azf`, `.goo`, `.lumen` and `.nanodlp` layer previews. Its `.aff` encoder does not provide layer decoding and raises `UnsupportedLayerPreviewError`, a subclass of `LayerPreviewError`.

Estimation generates column supports automatically and reports total, model and support usage in grams and ml. Print time uses configured exposure, waits and motion. `output_mesh=Path("supported.stl")` optionally exports the supported mesh. Models are centered and normalized in Z before slicing. Support detection compares vector cross-sections at the configured layer height and keeps only the current and previous model layer in memory. `scan_pixel_size_mm` is retained for API compatibility and no longer controls support detection. Contacts may share an existing support footprint; every new island must overlap the previous model layer or a generated support. Straight and inclined columns are checked for model collisions. If the search cannot find a valid support with the configured dimensions, `SupportCollisionError` reports the island height. Native calls release the GIL.

When the support generator cannot place a collision-free column with the configured dimensions, estimation raises `SupportCollisionError`.

Column clearance is checked against the model using the same 32-sided frustums as the exported support mesh, allowing contact penetration of one tip radius at model-facing ends. Island detection checks connectivity to the previous sampled layer and omits surface details falling entirely between slice planes. Components missed by the initial scan are scanned again locally at a finer resolution. If vertical placement fails for a floating island, a bounded search offsets the shaft and inclines its contact heads by at most 45 degrees. Both ends must remain anchored to the build plate or model, and the entire support must pass the collision check. Short model-to-model bridges preserve the configured taper angles, reducing the shaft diameter toward the tip diameter when full-length tapers cannot fit. An island without a valid support raises `SupportCollisionError`; an unresolved component raises `SupportScanMissedComponentError`. Both are available from `pysl1c3r.core`. Geometry checks do not establish mechanical printability for a particular resin and printer.

Support material estimates account for overlaps between support columns. The exported STL contains separate closed shells, so summing their signed volumes counts overlapping regions more than once; it is not a measurement of the union. On the Sappho regression model, the estimate is 62.61 mm³ and the exported shell volumes minus the model volume are 63.65 mm³. The source model has self-intersections. This comparison is specific to that model and does not establish printability or a general error bound.

The wheel includes the Rust extension and encoder licenses; no Rust toolchain is required at runtime. The vendored DragonFruit source is based on stable release `v0.2.2`; revisions and local adaptations are recorded in `src/native/dragonfruit/core/SOURCES.json`.

## Native schema generators

The generators read the native configuration registry and C++/Rust data declarations. They write explicit Pydantic classes to `input.py` and `output.py`. They do not inspect slicer CLI commands or logs. Public wrapper classes and their settings/result types remain unchanged.

Run from a checkout with the built wheel and development dependencies installed. Prusa and Orca need their matching native Ninja build trees; the generator compiles a small registry reader using the core's compiler and link settings. DragonFruit reads the vendored Rust declarations directly.

```bash
python scripts/prusaslicer/generate_schemas --source /src/PrusaSlicer --build-dir /build/prusa --output src/pysl1c3r/schemas/engines/prusa_slicer
python scripts/orcaslicer/generate_schemas --source /src/OrcaSlicer --build-dir /build/orca --output src/pysl1c3r/schemas/engines/orca_slicer
python scripts/dragonfruit/generate_schemas --source src/native/dragonfruit --output src/pysl1c3r/schemas/engines/dragonfruit
```

The generated models describe native transport records: for example, native and public estimate times are numbers of seconds. Rust fields without Serde defaults remain required in the generated input models. Wrapper models continue to provide application defaults and validate geometry and material totals. Unknown source types cause generation to fail rather than producing an untyped field. Change the generator and regenerate files instead of editing generated classes.

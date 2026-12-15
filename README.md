# pysl1c3r

Synchronous Python wrappers for Prusa FDM/SLA and Orca FDM through pybind11, and DragonFruit SLA through PyO3. Operations run in the Python process without AppImages, CLI subprocesses or UVTools.

Version 0.7.0 renames the distribution and import package from `slicer-engine` / `slicer_engine` to `pysl1c3r`. Replace the dependency and import paths when upgrading. The old import name is not provided; applications that cannot migrate can continue using 0.6.x. Pickled objects referring to the old package must be loaded with 0.6.x and their data migrated before upgrading.

```bash
python -m pip install --only-binary=:all: --index-url https://nexus.3dcra.net/repository/pypi-group/simple pysl1c3r==1.0.0rc3
```

Update both top-level and nested imports:

```python
# Before (0.6.x)
from slicer_engine import PrusaSlicer, PrusaSlicerSLA
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings, PSSLASliceSettings
```

```python
# After (0.7.0)
from pathlib import Path
from pysl1c3r import PrusaSlicer, PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings, PSSLASliceSettings

model = Path("model.stl")
fdm_estimate = PrusaSlicer().estimate(model, settings=PSFDMSliceSettings(output=Path(".")))
sla_estimate = PrusaSlicerSLA().estimate(model, settings=PSSLASliceSettings(output=Path(".")))
print(fdm_estimate.material_g, sla_estimate.material_g)
```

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

See the [Python API overview](docs/api.md) for engine operations, model imports and units.

Wrappers delegate to `slicer`, `model_info` and `project_exporter`. They retain the shared base classes, generic settings/result types and validation through `BaseSlicer.slice → _before_slice → _slice`. Prusa keeps separate `common`, `fdm` and `sla` components.

Dragonfruit's `info()` requires a closed, consistently oriented mesh. Its `manifold` field also checks vertex connectivity; it does not check geometric self-intersections.

Settings retain the existing profiles and grouped overrides. Their optional `options` field accepts the explicit `PrintOptions` model from `pysl1c3r.schemas.engines.prusa_slicer.input` or `orca_slicer.input`. These models describe the native configuration registry; they contain no CLI commands. `slice()` returns a typed `SliceResult` containing the output path, estimate and resolved native settings.

Settings are applied in this order: native defaults, selected profiles, instance overrides, then explicitly supplied call overrides. Within either override layer, flat `options` take precedence over grouped options. A call's profile selectors replace the instance selectors; Orca selectors must belong to the instance's profile family. Partial groups preserve their other instance fields. An omitted field or an optional `None` inherits the earlier value; explicit `False` and `0` override it when the field accepts them. Lists replace the entire earlier list. A `None` element inside a native nullable list retains its upstream meaning (`nil`). Native option defaults are not applied over a selected profile unless explicitly supplied. Caller settings are not mutated.

Dragonfruit applies instance settings, explicitly supplied `estimate` fields, then explicitly supplied job dimensions and layer height. Job defaults do not override instance settings. A job's material timing metadata is derived from those effective estimate settings.

`estimate()` calculates toolpaths or SLA geometry and supports without writing G-code or a print archive. It returns total, model and support usage in grams and ml, and print time in seconds. SLA support usage includes the pad. FDM totals can include skirts, brims and purging. Multiple input files form one scene.

Volumes use ml (= cm³); geometry coordinates use mm. Weights use the configured material density. Weight and time fields are required and nonnegative; volumes may be `None` if unknown. Estimate and calculation times are expressed in seconds. FDM model plus support usage can be less than the total because auxiliary extrusion is included only in the total. Dragonfruit totals equal model plus supports. Estimates predict slicer behavior; physical consumption and printer time require measurements.

STL, OBJ, 3MF and STEP are supported. Prusa's `merge` and Orca's `arrange` use upstream placement functions. Other supported transforms include scaling, rotations and placement on the bed; unsupported transforms raise an error. Native calculations release the GIL. `threads` controls parallelism; `release_memory` releases reusable allocator buffers after a job.

Arranging models uses a single physical plate and raises `BuildPlateExceededError` if an object cannot fit within the configured volume. Orca arrangement respects bed exclusion areas and permits rotation when `allow_rotations=True`. Configuration validation reports placement failures without slicing.


## Inspecting 3MF projects

`inspect_3mf_structure(path)` from `pysl1c3r.utils.project_3mf` reads objects, plate references, materials, previews and saved estimates without slicing. `read_3mf_preview(project, preview)` from `pysl1c3r.utils.project_3mf.preview` retrieves an embedded preview. Missing metadata remains absent, and unresolved plate references are reported explicitly.

Create a project for PrusaSlicer FDM or OrcaSlicer from models:

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate, Project3MFCreateObject, Project3MFCreatePart,
    Project3MFCreatePlate, Project3MFMaterialSlot, Project3MFPrinter,
)

project = Project3MFCreate(
    plates=[Project3MFCreatePlate(plate_id=1, objects=[
        Project3MFCreateObject(parts=[
            Project3MFCreatePart(file_path=Path("model.stl"), material_slot=1)
        ])
    ])],
    material_slots=[
        Project3MFMaterialSlot(slot=1, color="#FF0000", material="PLA"),
        Project3MFMaterialSlot(slot=2, color="#00FF00", material="PLA"),
    ],
    printer=Project3MFPrinter(bed_shape_mm=[(0, 0), (200, 0), (200, 200), (0, 200)]),
)
OrcaSlicer().create_project(project, output_file_path=Path("project.3mf"))
```

Objects and parts accept `Project3MFTransform` matrices in 3MF order. Plate and material slot IDs must be consecutive from 1. Multiple plates require a bed shape; Prusa does not support plate names, filament IDs or alpha in filament colors. Material settings supplied for one slot must also be supplied for the other slots. If colors are omitted, Orca writes its default filament color for each slot. Unsupported data and unrepresentable transforms raise an error. The output must not already exist, and source files are left untouched.

Convert a supported Bambu-compatible project to a separate PrusaSlicer project:

```python
from pathlib import Path
from pysl1c3r.utils.project_3mf import normalize_3mf_for_prusa

result = normalize_3mf_for_prusa(
    Path("bambu.3mf"), output_file_path=Path("prusa.3mf")
)
print(result.unconverted_settings, result.metadata_losses, result.property_losses)
```

The output must not already exist. The result also lists source archive entries and unreferenced objects omitted from the rebuilt project. It preserves supported part assignments, paint, geometry, plate placement and selected settings, including common infill patterns, skirt, nozzle temperatures and whether supports are enabled or restricted to the build plate. Support style and other unconverted settings are listed separately. `plate_metadata_losses` identifies omitted plate metadata, including physical extruder mappings; standard 3MF material properties and Orca face properties are also reported as lost. Inspect the result before using the converted project. Conversion requires resolved, consecutive plate references and, for multiple plates, a supported bed shape. It rejects ambiguous part mappings and unsupported geometry rather than guessing.

## Painting 3MF regions

`paint_3mf` writes a separate project. Regions refer to a model path, object ID and zero-based triangle indices from that object's mesh; every instance of the same mesh is affected. Material paint selects a configured filament slot and can be removed with `material_slot=None`.

Open the resulting file directly in the slicer matching its format to keep its project settings and plates. Passing an existing project through the engine's `export_project` may discard filament settings and plate metadata.

```python
from pathlib import Path
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPaintMaterial, Project3MFPaintRegion,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure, paint_3mf

source = Path("project.3mf")
mesh = inspect_3mf_structure(source).instances[0].placed_objects[0]
region = Project3MFPaintRegion(
    model_path=mesh.model_path, object_id=mesh.object_id, triangle_indices=(0, 1),
)
result = paint_3mf(
    source, Project3MFPaintMaterial(region=region, material_slot=2),
    output_file_path=Path("painted.3mf"),
)
print(result.possibly_stale_entries)
```

The example selects the first mesh in the project created above and requires at least two triangles. A missing input file, unknown region or missing or ambiguous filament slot is rejected. The filament color comes from the selected slot in the project. Recognized previews, sliced G-code and slicer estimate metadata may become stale and are listed in `possibly_stale_entries`. The output must not already exist; the source is preserved.

Prusa and Orca use the print settings embedded in a 3MF as the base for slicing, estimation and configuration validation. Explicit profiles and settings supplied to the wrapper take precedence. Profile compatibility checks are skipped for 3MF because they cannot yet evaluate the project's complete configuration. Conflicting project settings in multiple files and settings outside the backend's valid ranges are rejected. A project's custom G-code must be compatible with the selected backend; incompatible commands are reported as errors.

Inspection rejects duplicate or unsafe archive paths and limits archives to 10,000 entries and 2 GiB of declared uncompressed data. Model XML is limited to 512 MiB per entry, other XML to 64 MiB, and previews to 16 MiB; model structure and placement counts are also bounded. The model mesh is streamed rather than retained. ZIP directory metadata must still be read when opening an archive, and these checks do not establish that geometry is printable.

## Validating model geometry

Use `validate_geometry(path)` from `pysl1c3r.utils.geometry_validation` to check STL, OBJ, 3MF and STEP models and get typed findings and lists of checks performed and skipped without slicing. OrcaSlicer is used by default; pass `backend="prusa"` to use PrusaSlicer, which cannot load every Bambu 3MF project. Disconnected components are warnings. Orientation is evaluated for a closed, consistently wound single shell. Self-intersection checks are currently reported as skipped.

Use `repair_stl_geometry(path, output_path=...)` to explicitly repair an STL with OrcaSlicer, or pass `backend="prusa"` for PrusaSlicer. It writes a new binary STL without replacing an existing file and returns validation reports before and after repair. PrusaSlicer also provides repair statistics; OrcaSlicer does not expose them. Open edges and other findings may remain; self-intersections are not checked.

`engine.validate_configuration(*files, settings=...)` checks the configured build volume without slicing. Prusa and Orca also run their native print and profile compatibility checks; Orca checks bed exclusion areas. The result reports `fits`, `model_checked`, `print_checked`, `errors` and `skipped`. Profile conditions that cannot be evaluated are reported as skipped; vendor metadata is not checked. Dragonfruit checks the configured footprint and support elevation, and checks height when `build_height_mm` is provided. It reports print configuration and profile compatibility checks as skipped; generated supports and mesh geometry are not validated by this operation.

## Materials and plates

Orca settings accept ordered `filaments` and `material_assignments` using `OrcaMaterialAssignment`. Object and part indices start at zero; filament slots start at one. An object assignment applies to its parts, and a part assignment overrides it. Colors and purge settings use Orca's typed `PrintOptions` fields. Choose printer and filament profiles compatible with the physical printer and its material feeder.

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaMaterialAssignment, OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions

settings = OrcaSlicerBBLSliceSettings(
    printer="Bambu Lab P1P 0.4 nozzle",
    process="0.20mm Standard @BBL P1P",
    filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
    material_assignments=[
        OrcaMaterialAssignment(object_index=0, filament_slot=1),
        OrcaMaterialAssignment(object_index=1, filament_slot=2),
    ],
    options=PrintOptions(curr_bed_type="Textured PEI Plate", enable_prime_tower=True),
)
result = OrcaSlicer().slice(Path("model.stl"), Path("second-model.stl"), settings=settings)
print(result.output_path)
```

The purge volume matrix must be square and cover every used filament slot. The default has four slots; provide `flush_volumes_matrix` for more.

During filament changes, Orca restores the configured extrusion mode if a custom filament start, end or change macro leaves it switched by `M82` or `M83`. When returning to absolute extrusion, it also resets the extruder position to keep generated moves synchronized.

PrusaSlicer FDM and SLA accept a 1-based `plate_id` in slicer or slice settings for a Prusa 3MF project. Estimates and slice results identify the selected plate:

```python
from pathlib import Path
from pysl1c3r import PrusaSlicer
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings

settings = PSFDMSliceSettings(output=Path("/tmp"), plate_id=2)
estimate = PrusaSlicer().estimate(Path("project.3mf"), settings=settings)
print(estimate.plate_id, estimate.material_g)
```

For SLA, use `PrusaSlicerSLA` and `PSSLASliceSettings`:

```python
from pathlib import Path
from pysl1c3r import PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import PSSLASliceSettings

settings = PSSLASliceSettings(output=Path("/tmp"), plate_id=2)
estimate = PrusaSlicerSLA().estimate(Path("project.3mf"), settings=settings)
print(estimate.plate_id, estimate.material_g)
```

Selecting a Prusa plate requires a single 3MF project. Arranging the selected plate with `merge` is unsupported and raises `PlateOperationUnsupportedError`. The same selection applies to `slice()` and `validate_configuration()`.

Select a plate from an Orca or Bambu 3MF project with `plate_id`. The estimate identifies its objects and reports material usage per filament slot:

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings

settings = OrcaSlicerBBLSliceSettings(plate_id=2)
estimate = OrcaSlicer().estimate(Path("project.3mf"), settings=settings)
assert estimate.plate is not None
print(estimate.plate.instances)
for filament in estimate.filaments:
    print(filament.filament_slot, filament.material_g)
```

Material totals include extrusion such as purge. Orca does not expose a separate purge-only amount, so `purge_material_g` and `purge_material_ml` are `None`.

Orca plate selection requires one 3MF project with consecutive plate IDs starting at 1 and unambiguous object references. Invalid or missing plate references raise `ValueError`. The same selection applies to `slice()` and `validate_configuration()`; without a selected plate, `estimate.plate` is `None`. Prusa results expose the selected `plate_id`, but do not provide Orca's per-filament usage breakdown.

## Printer and material profiles

Prusa FDM includes the 0.4 mm CORE One printer, Prusament PLA and 0.20 mm SPEED presets from the [pinned PrusaSlicer 2.9.7 manufacturer bundle](https://github.com/prusa3d/PrusaSlicer/blob/450d70dd81c9b8990bc6bc8e690e31f82ddceb11/resources/profiles/PrusaResearch.ini), with inheritance resolved. The manufacturer bundle identifies the printer model as CORE One and CORE One+. Select these presets with `PSFDMSlicerSettings(printer_profile="Prusa CORE One 0.4 nozzle", material_profile="Prusament PLA @COREONE", print_profile="0.20mm SPEED @COREONE 0.4")`.

Orca also includes its own CORE One profiles. Accepted profiles found in the pinned Orca backend's vendor manifests use its resolved settings; accepted profiles absent from those manifests retain their existing settings. This does not establish identical results for every project or configuration. For example:

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerPrusaSlicerSettings

settings = OrcaSlicerPrusaSlicerSettings(
    printer="Prusa CORE One 0.4 nozzle",
    process="0.20mm SPEED @CORE One 0.4",
    filaments=["Prusament PLA @CORE One"],
)
print(OrcaSlicer(slicer_settings=settings).estimate(Path("model.stl")))
```

The Orca and Prusa profiles are separate; do not assume their settings are identical. The Orca profile names CORE One and does not explicitly identify CORE One+. Both profile sets use a 250 × 220 × 270 mm volume, as stated by [Prusa](https://www.prusa3d.com/core-one/).

For Dragonfruit, `get_printer_settings(printer, settings)` accepts `"photon_mono_m7_max"` or `"sonic_mega_8k_v2"` and returns a copy of the supplied settings. For the Photon and Anycubic Standard Resin, [Anycubic's resin manual](https://store.anycubic.com/pages/resin-user-manual) supplies exposure, motion and 0.05 mm layer height; its [product listing](https://store.anycubic.com/collections/11th-aniversary) supplies the 298 × 164 × 300 mm volume. Set resin density and wait before exposure yourself: the manufacturer's light-off time does not establish an equivalent Dragonfruit wait, and an exact density for grey resin has not been verified. Other fields, including support settings and wait after exposure, remain as supplied.

For the Sonic Mega 8K V2, only the [manufacturer's build volume](https://helpcenter.phrozen3d.com/hc/en-us/articles/6316129319705-How-to-Manually-Add-Your-3D-Printer-to-Slicer-Software) is set. Exposure, density and motion remain as supplied; no manufacturer profile for this printer with Anycubic Standard Resin has been verified.

```python
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    get_printer_settings,
)

# Replace these example values with measurements for your resin and printer.
photon = get_printer_settings(
    "photon_mono_m7_max",
    DragonfruitSlicerSettings(material_density_g_ml=1.13, wait_before_exposure_s=0.5),
)
phrozen = get_printer_settings(
    "sonic_mega_8k_v2",
    DragonfruitSlicerSettings(
        material_density_g_ml=1.13, exposure_time_s=3.5,
        bottom_exposure_time_s=30, bottom_layer_count=5,
        lift_distance_mm=8, lift_speed_mm_min=60,
        retract_speed_mm_min=150, wait_before_exposure_s=5,
    ),
)
```

Orca can orient a model for Dragonfruit without slicing:

```python
from pathlib import Path
from pysl1c3r import DragonfruitSlicer, OrcaSlicer

prepared = (
    OrcaSlicer()
    .prepare_mesh(Path("model.stl"))
    .auto_orient()
    .rotate_z(45)
    .center()
    .save(Path("prepared.stl"))
)
estimate = DragonfruitSlicer().estimate(prepared.output_path)
```

Operations run in the specified order when `save()` is called. `center()` places the model at XY zero and on the build plane. The result includes its bounds and a 4×4 transformation matrix. Preparation accepts a single-object STL or STEP and creates a new STL without overwriting existing files.

## Tested platforms

The following checks use Python 3.12 and the packages listed below. They cover
installation, estimates and representative exports; they do not establish
physical print quality or compatibility with every system configuration.

| System | Architecture | Tested environment | Package |
| --- | --- | --- | --- |
| Ubuntu | x86_64 | 24.04, glibc 2.39 | 1.0.0rc2 |
| Ubuntu | x86_64 | 26.04, glibc 2.43 | 0.7.1 |
| macOS | arm64 | 27.2.1 | 1.0.0rc2 |
| macOS | arm64 | 26.6.2 in a VM | locally built 1.0.0rc3 wheel |
| Windows Python under Wine | x86_64 | Python 3.12, Wine 9.0 on Linux | 1.0.0rc3 |

The Linux wheel has a `linux_x86_64` tag, which does not encode a minimum glibc
version. The published macOS wheel has a `macosx_27_0_arm64` tag; the locally
tested wheel targets macOS 26. Intel macOS, Linux arm64, native Windows and
other Python versions are unverified.
Direct installation from Nexus was tested on Linux and macOS. Nexus access may
require credentials in `.netrc` and a trusted server certificate.
The Windows wheel has a `win_amd64` tag. The published 1.0.0rc3 wheel was tested
under Wine, not on a native Windows host. Wine results do not establish native Windows support.

Install the 1.0.0rc3 Windows wheel under Wine with a Python
3.12 interpreter that has pip and access to Nexus:

```bash
wine /path/to/python.exe -m pip install --only-binary=:all: --index-url https://nexus.3dcra.net/repository/pypi-group/simple pysl1c3r==1.0.0rc3
```

## Structure

Python code and binding `.so`/`.pyi` files live in `src/pysl1c3r`, C++ and Rust in `src/native`, and tests in `src/tests`. Build and test scripts live in `scripts`. The project remains one `pysl1c3r` distribution.

## Build and test

Building requires Python 3.12, CMake 3.27 or newer, Ninja, a C++17 compiler, Rust 1.97.0 or newer, and uv. Native development dependencies are installed with `scripts/install_build_dependencies.sh` (Homebrew on macOS, apt as root on Ubuntu 24.04). On macOS, install Xcode Command Line Tools first with `xcode-select --install`. The build script prepares pinned upstream checkouts and dependencies, then invokes CMake to compile the bindings. Builds disable GUI and localization targets while preserving STEP support. Orca uses OpenCV for textured model processing. Build, tests and runtime do not require Docker.

The backends use PrusaSlicer 2.9.7, OrcaSlicer 2.5.3 and Dragonfruit 0.2.3. The Prusa and Orca revisions are pinned in `src/native/core/`; Dragonfruit provenance is in `src/native/dragonfruit/core/SOURCES.json`. Prusa's SLA estimate calculates material and time statistics without rasterizing layers.

Each backend's upstream license is AGPL-3.0; Dragonfruit specifies AGPL-3.0-or-later for its core and separate licenses for its plugins. Prusa and Orca use Open CASCADE Technology for STEP support. The wheel includes native license notices under `pysl1c3r/licenses`.

The source distribution includes selected pinned PrusaSlicer and OrcaSlicer source and dependency directories in `src/native/upstream-sources`, including their `libnest2d` sources. It also includes the Open CASCADE sources used by the macOS builds and the Ubuntu 24.04 libraries, including Ubuntu's packaging patches. Native builds still fetch their upstream dependencies.

When building from the source distribution, CMake uses these bundled slicer sources unless explicit source paths are supplied. Native build dependencies must still be installed and their prefixes configured; the bundled archives alone are not sufficient for a build.
Prusa's bundled libigl source excludes `ply.h`; its PLY reader and extension
guessing functions cannot be rebuilt from this archive. Prusa's diagnostic
mesh output uses OBJ instead.

For example, on macOS, build both C++ backends from an extracted source
distribution using prepared dependency prefixes for the host version:

```bash
export CMAKE_PREFIX_PATH="/path/to/prusa-deps;/other/dependency/prefixes"
export ORCA_DEPS=/path/to/orca-deps
export CMAKE_POLICY_VERSION_MINIMUM=3.5
export MACOSX_DEPLOYMENT_TARGET="$(sw_vers -productVersion | cut -d. -f1).0"
uv run --no-project --python 3.12 --with pybind11 bash -c '
  cmake -S . -B build/from-sdist -G Ninja \
    -DSLICER_ENGINE_BACKENDS="prusa;orca" \
    -DSLICER_ENGINE_ORCA_DEPS_PREFIX="$ORCA_DEPS" \
    -DCMAKE_PREFIX_PATH="$CMAKE_PREFIX_PATH" \
    -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET" \
    -DPython_EXECUTABLE="$(command -v python)" &&
  cmake --build build/from-sdist --target prusa orca
'
```

The compiled backends are installed under `build/from-sdist/stage`; this
command does not produce a wheel. The prefixes must contain dependencies built
for the target platform. To rebuild with changes, edit the extracted sources
under `build/from-sdist/sources` and run the command again.

`libnest2d` is built as a separate library for each backend. To rebuild it, run
`bash scripts/build_wheel.sh`, edit the relevant files in
`build/native/prusa-source` or `build/native/orca-source`, and run the same
command again. The resulting wheel contains the rebuilt libraries alongside the
bindings. Use the same platform, dependencies and build settings as the
installed wheel when replacing a library; incompatible binaries cannot be
interchanged.

For example, rebuild Ubuntu's `TKernel` from the extracted source distribution after installing the native build dependencies:

```bash
mkdir -p build
dpkg-source -x src/native/occt-sources/opencascade_7.6.3+dfsg1-7.1build1.dsc build/occt-source
cmake -S build/occt-source -B build/occt -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_LIBRARY_TYPE=Shared -DUSE_TBB=ON -DUSE_TK=OFF \
  -DUSE_FREETYPE=OFF -DBUILD_MODULE_Draw=OFF
cmake --build build/occt --target TKernel
```

The rebuilt library is `build/occt/lin64/gcc/lib/libTKernel.so.7.6.3`.

On Linux, Orca's shared Open CASCADE 8 symbols have a private prefix so they
do not collide with Prusa's Open CASCADE 7. To replace a rebuilt Orca toolkit,
reconstruct the symbol map from the installed wheel and apply it to the rebuilt
library before replacing the corresponding file:

```bash
libdir=$(python -c 'from importlib.metadata import distribution; print(distribution("pysl1c3r").locate_file("pysl1c3r/engines/lib"))')
nm -D --defined-only -P "$libdir"/libTK*.so.* | \
  awk '$1 ~ /^pysl1c3r_occt8_/ {name=$1; sub(/^pysl1c3r_occt8_/, "", name); print name, $1}' | \
  LC_ALL=C sort -u > occt8-symbols.map
patchelf --rename-dynamic-symbols occt8-symbols.map path/to/rebuilt/libTKDESTEP.so.8.0
```

The replacement must be ABI-compatible with the bundled toolkit and its dependencies.

This software is based in part on the work of the Independent JPEG Group.

```bash
bash scripts/build_wheel.sh dist
bash scripts/run_local_tests.sh dist/*.whl
```

`CMAKE_BUILD_PARALLEL_LEVEL` defaults to one compiler job. Existing source checkouts and Prusa dependency installations can be selected with `SLICER_ENGINE_PRUSA_SOURCE`, `SLICER_ENGINE_ORCA_SOURCE` and `SLICER_ENGINE_PRUSA_DEPS_PREFIX`.

Regular CI downloads three native archives from GitLab Package Registry and packages them with the current Python sources. The Linux tests require a C++ compiler and oneTBB headers to build a test helper; neither is needed at runtime. The manual `native-build` matrix has independent Prusa, Orca and Dragonfruit jobs. Prusa builds FDM and SLA together; Dragonfruit skips C++ slicer checkouts and SDK dependencies. Each artifact key tracks its backend's sources, patches, build inputs and Python/platform ABI. Common C++ interface changes invalidate Prusa and Orca; an Orca patch changes only Orca's key. Orca also tracks Prusa's dependency-recipe revision because its SDK bootstrap reuses those recipes. Python-only edits reuse all three archives.

If an artifact is missing, run its `native-build` matrix job, then retry `test`. Native archives remain available independently of expiring job artifacts. Shared dependency files must have identical contents across archives; combining conflicting libraries fails instead of overwriting them.

Select a local build with `SLICER_ENGINE_BACKEND=prusa bash scripts/build_wheel.sh dist` (or `orca` / `dragonfruit`; the default builds all three). `python scripts/native_artifacts.py pack prusa path/to/built.whl prusa.tar.gz` extracts one backend's libraries and licenses. `python scripts/native_artifacts.py key all` prints the three artifact versions. In CI, `download all path/to/native` assembles the matching archives; set `SLICER_ENGINE_NATIVE_DIRECTORY` to that directory before building the final wheel. Python modules and type stubs always come from the current checkout.

Backend-specific builds produce a wheel; the default all-backend build also produces the source distribution.

The macOS build targets the host architecture (Apple Silicon or Intel) and uses the host macOS major version as its default deployment target; override `MACOSX_DEPLOYMENT_TARGET` to request an older version for testing. The Apple Silicon CI build targets macOS 26. It builds OpenSSL and XZ from pinned sources for that target and puts them ahead of Homebrew libraries in `CMAKE_PREFIX_PATH`; changing the wheel tag alone cannot make newer libraries compatible with an older system. CI tests the resulting wheel on macOS 27, so operation on macOS 26 remains unverified. Wheels include native libraries and licenses; runtime installation needs no compiler or Homebrew.

Windows wheels are cross-compiled on Linux with the MinGW-w64 x86-64 POSIX
toolchain and the `x86_64-pc-windows-gnu` Rust target. The build also needs
CMake, Ninja, Git, curl, unzip, Python 3.12 and the Python build dependencies.
For example, build the Prusa backend in a separate directory with:

```bash
SLICER_ENGINE_WINDOWS_BUILD_DIRECTORY=build/windows-prusa bash scripts/windows/build_native.sh prusa
```

The `native-build-windows` matrix builds the three backend archives separately;
`test-windows-wine` assembles a complete wheel and tests it with Windows Python
under Wine. See `.gitlab-ci.yml` for the CI environment and commands.

The `native-build-macos-arm64` matrix publishes three backend archives; `test-macos-arm64` assembles and tests a wheel from Registry. For 1.0.0rc4, Linux, macOS and Wine tests must pass before release publishes the wheels. Wrapper release acceptance covers API behavior, agreement with the native backends and package installation; physical-print calibration is outside that scope.

Tests run against the installed wheel in an isolated environment and cover native slicing and estimation, profiles, supports, Unicode STEP paths, 3MF export and recovery after failed jobs. Python coverage must reach 100%, excluding abstract declarations.

Compare estimates with a reference slicer's full G-code or SL1 export using `scripts/compare_upstream.py`:

```bash
python scripts/compare_upstream.py --engine prusa-fdm --executable /path/to/prusa-slicer \
  --output build/comparison src/tests/test_data/raw_data/fdm_stls/CaliCat_Platform.stl
```

Other engines are `prusa-sla` and `orca`; `--supports` enables automatic supports (and the SLA pad). The script uses the wrapper's default profiles, sets two native threads, and matches placement without automatic rotations. For Orca, it translates a copy of the STL to the configured bed center and supplies that same copy to both engines. Prusa receives an explicit bed center. SLA rasterization uses 256×256 pixels in the reference export. Results include file/profile hashes, the reference command, signed differences and fixed tolerances: 0.0051 g/ml and 1.01 s for FDM footer rounding, 0.00001 g/ml/s for SLA archive statistics. A difference outside tolerance returns exit code 1. The script compares total usage and time; file statistics do not independently expose model/support role weights. `--command-prefix` can run the executable in an existing reference environment.

Match the reference CPU budget as well. On Linux, append `taskset -c CPU_A,CPU_B` to the command prefix, selecting two CPUs available to the job. When using Docker for the reference, place `taskset` after the image name. Unrestricted CLI runs produced different support geometry on two corpus models even with identical profiles; the report records the controlled runs and those observations. This comparison does not establish invariance across thread counts.

On macOS arm64, a comparison with official PrusaSlicer 2.9.7 gave these estimate-minus-export deltas: FDM CaliCat without supports +0.00291 g, +0.000086 ml and +0.502 s; FDM `cap.stl` with supports −0.00444 g, −0.004874 ml and +0.316 s; SLA `cap.stl` with supports and pad −0.00000016 ml and +0.00000031 s. The library used two threads and the Prusa CLI received `--threads 2`. The reference exports contain total material and time, not separate model and support quantities.

Official OrcaSlicer 2.3.1 on the same Mac did not match the library within those tolerances for `cap.stl`: with supports the estimate exceeded the export by 0.1482 g, 0.1133 ml and 15.23 s; without supports the differences were 0.1559 g, 0.1307 ml and 19.50 s. A repeat with supports produced a different reference total (49.49 g rather than 49.50 g). The library used two threads; the Orca CLI was not restricted to two CPUs. The cause of these differences is not established, so these measurements are not a general error bound.

To measure repeated estimates on real models, run each backend in its own process:

```bash
uv run --no-sync python scripts/benchmark_runtime.py --engine prusa-sla --repeat 30 path/to/model.stl
```

The script requires the built wheel and development dependencies. It emits JSON Lines with wall time, process CPU time, RSS before/after each job and the process-wide peak RSS, in MiB. The first estimate includes its initial setup, but timing excludes imports and engine construction; later iterations show retained memory. Failed estimates record `error` and a null `estimate`; subsequent jobs still run, and the script exits nonzero if any job failed. Choose `prusa-fdm`, `prusa-sla`, `orca` or `dragonfruit`, and pass multiple models to alternate workloads. `--no-release-memory` disables the Prusa/Orca allocator cleanup for comparison. Run without other compute-heavy workloads when comparing timings. Native libraries release the GIL, but calls within each C++ backend are serialized to protect upstream global state. For a hard timeout or memory limit, the application must own a separate worker process; cancelling a Python thread does not stop native computation.

When using `concurrent.futures`, a timeout limits how long the caller waits, not how long the slicer runs. `Future.cancel()` can cancel a queued operation, but returns `False` once it is running. Exiting a `ThreadPoolExecutor` context waits for running operations to finish. Do not mutate an engine's settings while it is in use by another thread.

See the [Linux and macOS runtime measurements](scripts/benchmark_runtime.md) for workloads, memory observations and error recovery.

## Errors

Malformed or unreadable models raise `ModelReadError`. Failures during native estimation, slicing and preview raise `NativeSlicerError`; native project-export failures raise `Export3MFError`. These exceptions inherit `BaseSlicerError`, expose the native message in `detail`, and retain the original exception in `__cause__`. Import them from `pysl1c3r.core`.

Input validation remains separate: `slice` and `estimate` raise `FileNotFoundError` for missing files, `ValueError` for unsupported formats or an empty file list, and `ModelToSmallError` for negligible model volume. Pydantic settings validation raises `ValidationError`; unsupported transforms raise `ValueError`. A native failure does not make the engine instance unusable.

## DragonFruit SLA

`DragonfruitSlicer` uses native Rust libraries without Node.js or CLI subprocesses. It accepts binary STL and triangle position buffers (`.bin`). `DragonfruitSliceSettings` configures both `estimate` and `slice`; its `estimate` field contains resin timing, density and automatic support settings, while `job` configures rasterization and the output format. Explicit job dimensions and layer height apply to both operations.

```python
from pysl1c3r import DragonfruitSlicer
from pysl1c3r.schemas.engines.dragonfruit import DragonfruitSliceSettings, EstimateSettings

slicer = DragonfruitSlicer()
settings = DragonfruitSliceSettings(estimate=EstimateSettings(exposure_time_s=3))
estimate = slicer.estimate(model, settings=settings)
result = slicer.slice(model, settings=settings)
previews = slicer.preview_layers(result.output_path, range(1, 4))
```

`preview_layers` returns layer numbers mapped to PNG bytes for supported archives, including CTB, GOO, AZF, NanoDLP and Lumen. Layer numbers start at 1; Python range stop is exclusive, and steps and reverse ranges are supported. An empty range returns an empty mapping. A layer below 1 raises `ValueError`; unreadable archives and out-of-range layers raise `LayerPreviewError`.

Estimation generates column supports automatically and reports total, model and support usage in grams and ml. Print time uses configured exposure, waits and motion. `output_mesh=Path("supported.stl")` optionally exports the supported mesh. Models are centered and normalized in Z before slicing. Support detection compares vector cross-sections at the configured layer height and keeps only the current and previous model layer in memory. `scan_pixel_size_mm` is retained for API compatibility and no longer controls support detection. Contacts may share an existing support footprint; every new island must overlap the previous model layer or a generated support. Straight and inclined columns are checked for model collisions. If the search cannot find a valid support with the configured dimensions, `SupportCollisionError` reports the island height. Native calls release the GIL.

When the support generator cannot place a collision-free column with the configured dimensions, estimation raises `SupportCollisionError`.

Column clearance is checked against the model using the same 32-sided frustums as the exported support mesh, allowing contact penetration of one tip radius at model-facing ends. Island detection checks connectivity to the previous sampled layer and omits surface details falling entirely between slice planes. Components missed by the initial scan are scanned again locally at a finer resolution. If vertical placement fails for a floating island, a bounded search offsets the shaft and inclines its contact heads by at most 45 degrees. Both ends must remain anchored to the build plate or model, and the entire support must pass the collision check. Short model-to-model bridges preserve the configured taper angles, reducing the shaft diameter toward the tip diameter when full-length tapers cannot fit. An island without a valid support raises `SupportCollisionError`; an unresolved component raises `SupportScanMissedComponentError`. Both are available from `pysl1c3r.core`. Geometry checks do not establish mechanical printability for a particular resin and printer.

Dragonfruit support estimates account for overlaps between columns. Exported STL supports are separate closed shells, so their summed volume can count overlapping regions more than once. For the Sappho regression model, the estimate is 0.06261 ml and exported shell volume minus model volume is 0.06365 ml. The 2% test tolerance applies to this model, not to all geometries.

For the FDM overhang regression, Prusa and Orca support estimates agree within 0.5% with net extrusion in the exported G-code support sections. This tolerance applies to that test and its profiles.

The wheel includes the Rust extension and encoder licenses; no Rust toolchain is required at runtime. Vendored source provenance is recorded in `src/native/dragonfruit/core/SOURCES.json`.

## Native schema generators

The generators read the native configuration registry and C++/Rust data declarations. They write explicit Pydantic classes to `input.py` and `output.py`. They do not inspect slicer CLI commands or logs. Public wrapper classes and their settings/result types remain unchanged.

Run from a checkout with the built wheel and development dependencies installed. Prusa and Orca need their matching native Ninja build trees; the generator compiles a small registry reader using the core's compiler and link settings. DragonFruit reads the vendored Rust declarations directly.

```bash
python scripts/prusaslicer/generate_schemas --source /src/PrusaSlicer --build-dir /build/prusa --output src/pysl1c3r/schemas/engines/prusa_slicer
python scripts/orcaslicer/generate_schemas --source /src/OrcaSlicer --build-dir /build/orca --output src/pysl1c3r/schemas/engines/orca_slicer
python scripts/dragonfruit/generate_schemas --source src/native/dragonfruit --output src/pysl1c3r/schemas/engines/dragonfruit
```

The generated models describe native transport records: for example, native and public estimate times are numbers of seconds. Rust fields without Serde defaults remain required in the generated input models. Wrapper models continue to provide application defaults and validate geometry and material totals. Unknown source types cause generation to fail rather than producing an untyped field. Change the generator and regenerate files instead of editing generated classes.

Generate a model preview without slicing:

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.model_preview import ModelPreviewSettings

preview = OrcaSlicer().preview_model(
    Path("model.stl"), settings=ModelPreviewSettings(
        width=512, height=512,
        model_color=(240, 100, 40), background=(255, 255, 255, 0),
    )
)
Path("preview.png").write_bytes(preview.data)
```

Generated previews use the chosen model color and do not render material colors from the project. They are separate from embedded 3MF thumbnails.

Render a layer from a PrusaSlicer or OrcaSlicer G-code file:

```python
from pathlib import Path
from pysl1c3r.utils.gcode import render_gcode_layer

png = render_gcode_layer(Path("print.gcode"), layer=0, width=512, height=512)
Path("layer.png").write_bytes(png)
```

Layers are numbered from zero. Travel is gray and extrusion colors distinguish tool slots; these colors do not reproduce filament colors in the project. The parser reads the complete G-code file in memory. An absent layer or a multi-height file without recognized layer markers raises `ValueError`.

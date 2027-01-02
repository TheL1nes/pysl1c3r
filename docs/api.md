# Python API

This page describes the 0.7.1 interface. The compatibility policy for 1.0 is
being established separately; inclusion here does not yet promise stability.
Engine operations are synchronous; file inputs use `pathlib.Path`.

## Proposed compatibility policy for 1.0

Starting with 1.0.0, the supported interface comprises the imports and
operations documented here and in the README, including their documented
settings, result fields, defaults, units, validation and exceptions. Internal
modules, native bindings and undocumented attributes are not covered. The
1.0 release candidate is for testing and does not yet provide this guarantee.

Within a major version, minor and patch releases preserve the supported
interface. New optional settings, fields and operations may be added; callers
should allow additional result fields and enum values. Bug fixes can change
incorrect results or errors, and backend updates can change estimates and
generated files. Exact numeric results and binary-identical output are not
guaranteed across versions.

An intentional incompatible change requires a new major version. When a
supported feature is deprecated, its documentation and release notes identify
the replacement and earliest removal version. Where practical, calling it
also emits a `DeprecationWarning`. Removal occurs no earlier than the next
major version and after at least one minor release containing the deprecation.
Security and data-loss fixes may require an earlier change; release notes will
identify the break and migration steps.

## Engines and models

| Import from `pysl1c3r` | Instance settings | Per-call settings | Estimate result | Slice result |
| --- | --- | --- | --- | --- |
| `PrusaSlicer` / `PrusaSlicerFDM` (aliases) | `PSFDMSlicerSettings` | `PSFDMSliceSettings` | `PrusaPrintEstimate` | `PrusaSliceResult` |
| `PrusaSlicerSLA` | `PSSLASlicerSettings` | `PSSLASliceSettings` | `PrusaPrintEstimate` | `PrusaSliceResult` |
| `OrcaSlicer` | `OrcaSlicerBBLSlicerSettings`, `OrcaSlicerElegooSlicerSettings` or `OrcaSlicerPrusaSlicerSettings` | corresponding `*SliceSettings` | `OrcaPrintEstimate` | `OrcaSliceResult` |
| `DragonfruitSlicer` | `DragonfruitSlicerSettings` | `DragonfruitSliceSettings` | `Estimate` | `SliceResult` |

Settings are imported from `pysl1c3r.schemas.engines.prusa_slicer`,
`pysl1c3r.schemas.engines.orca_slicer`, or
`pysl1c3r.schemas.engines.dragonfruit`. Prusa results are in
`pysl1c3r.schemas.engines.prusa_slicer.plate_result`, Orca results in
`pysl1c3r.schemas.engines.orca_slicer.estimate`, and Dragonfruit results in
`pysl1c3r.schemas.engines.dragonfruit`. The Pydantic classes describe their
fields, defaults, constraints and JSON Schema; for example:

```python
from pysl1c3r.schemas.engines.dragonfruit import DragonfruitSlicerSettings

settings = DragonfruitSlicerSettings()
print(settings.layer_height_mm)  # 0.05 mm
print(DragonfruitSlicerSettings.model_json_schema())
```

Construct engines with `slicer_settings=...`; omitted settings use the
corresponding default model. Orca defaults to its Bambu model. Pass `settings=`
to `estimate`, `slice` or `validate_configuration` for per-call overrides.
The [settings precedence](../README.md) applies; unspecified values inherit
rather than replacing the whole instance configuration.

## Operations

All four engines expose `info(*files)`, `estimate(*files, settings=None)`,
`slice(*files, settings=None)`, `validate_configuration(*files, settings=None)`
and `export_project(*files, output_file_path=...)`. Model info is a list of the
backend's model-info type. Configuration validation returns
`ConfigurationValidation`, including checks skipped by the backend. Estimate
results share `PrintEstimate` fields; slice results include `output_path`,
`estimate` and effective `settings`. Prusa and Orca slice results also expose
`calculation_time` in seconds. Prusa and Orca FDM support `create_project`;
Orca additionally exposes `prepare_mesh` and `preview_model`. Dragonfruit
supports `output_mesh` on `estimate` and `preview_layers` for archives.
Inputs, plate restrictions and backend differences are described in the
[README](../README.md).

Material weights are grams; volumes are ml (cm³) and can be `None` when not
known. `estimated_print_time` and `calculation_time` are seconds; dimensions
are millimetres. FDM totals can include auxiliary extrusion that is absent
from model and support subtotals. Estimates are slicer predictions, not
physical measurements.

Other documented entry points include `validate_geometry` and
`repair_stl_geometry` in `pysl1c3r.utils.geometry_validation`,
`render_gcode_layer` in `pysl1c3r.utils.gcode`, and
`inspect_3mf_structure`, `read_3mf_preview`, `paint_3mf` and
`normalize_3mf_for_prusa` in `pysl1c3r.utils.project_3mf`. See the README for
their inputs, result types and limitations.

For example, estimate one model using the default settings of every engine:

```python
from pathlib import Path
from pysl1c3r import DragonfruitSlicer, OrcaSlicer, PrusaSlicer, PrusaSlicerSLA

model = Path("model.stl")
for engine in (PrusaSlicer(), OrcaSlicer(), PrusaSlicerSLA(), DragonfruitSlicer()):
    estimate = engine.estimate(model)
    print(type(engine).__name__, estimate.material_g, estimate.estimated_print_time)
```

## Errors and limits

Slicer exceptions are importable from `pysl1c3r.core`. `BaseSlicerError` is the
base for native-operation errors and exposes `status_code`, `detail`,
`slicer_steps` and `slicer_warnings`; native calls can leave `status_code` as
`None`. A translated native exception is available through `__cause__`.
Specific errors include `ModelReadError` for an unreadable model,
`Export3MFError` for project export failures and `NativeSlicerError` for other
native failures. Dragonfruit also maps specific native failures to subclasses
such as `BuildPlateExceededError`, `SupportCollisionError`,
`InvalidSlicerSettingsError`, `ModelWriteError` and `SliceArchiveError`.
Do not assume every native failure has a more specific subclass.

`estimate` and `slice` input checks can also raise standard exceptions: a missing model raises
`FileNotFoundError`; an empty file list or unsupported extension raises
`ValueError`. A model below the validator's minimum size raises
`ModelToSmallError`. Invalid Pydantic settings raise `pydantic.ValidationError`.
`PlateOperationUnsupportedError`, a `ValueError`, reports unsupported Prusa
plate operations. See the [README](../README.md) for plate, format, validation
and preview restrictions.

```python
from pathlib import Path
from pysl1c3r import DragonfruitSlicer
from pysl1c3r.core import ModelReadError

try:
    DragonfruitSlicer().estimate(Path("invalid.stl"))
except ModelReadError as error:
    print(error.detail)
```

This example requires an existing, unreadable `invalid.stl`. Missing input
instead raises `FileNotFoundError`. Catch only errors the application can
handle; do not treat a successful configuration check as proof of printable
geometry or physical print success.

## Migrating print settings to 1.1.5

Unknown options now raise a validation error, including in nested groups.
In Python and CLI settings files, put tree supports under
`process_options.support`.

```python
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
)

options = OrcaSlicerProcessOptions.model_validate(
    {"support": {"enable_support": True, "support_type": "tree(auto)"}}
)
assert options.to_dict()["enable_support"] == "1"
```

Use whole degrees for `support_threshold_angle` and a positive finite scale.
The old `fuzzy_skin_point_dist` spelling still works as input and serializes
as `fuzzy_skin_point_distance`. Remove `adaptive_layer_height`,
`smooth_coefficient`, `internal_bridge_support_thickness` and
`overhang_totally_speed` from Orca settings. The bundled engine rejects them.

## CLI diagnostics in 1.1.5

```sh
uv tool run pysl1c3r --json tool gcode-preview print.gcode --layer 0 --output layer.png
uv tool run pysl1c3r --json tool 3mf-estimate print.gcode.3mf
uv tool run pysl1c3r --json slicer orca validate-configuration part.stl --require-check build_volume
uv tool run pysl1c3r --json slicer orca validate-configuration part.stl --strict
```

Read stdout as one JSON document and inspect the exit status. Diagnostics
go to stderr. On a command error inspect `error.code` and `error.message`.
Validation reports use `passed`, `partial`, `failed` or `unsupported`.
Repeated `--require-check` options select mandatory checks. A skipped
mandatory check yields `VALIDATION_INCOMPLETE` and a nonzero exit status.
Strict mode requires every check, including checks the engine cannot run.

Orca's default X1 now uses its matching X1 PLA Basic profile. For sliced
3MF output, inspect `result.warnings` in Python or `warnings` in CLI JSON.
Each stored warning retains its plate, level, code and message. A warning
does not change your print temperatures.

### Saving a slice

```sh
uv tool run pysl1c3r slicer orca slice part.stl --output part.gcode
uv tool run pysl1c3r slicer orca slice part.stl --output part.gcode --overwrite
```

An explicit file name is reserved for a new result by default. The second
command replaces an existing output only after the slicer succeeds.
Without a file name, collisions produce numbered names. On filesystems
without hard links, a new output can be visible while it is being copied.

### Compact results and progress

```sh
uv tool run pysl1c3r --json --compact --progress-events slicer orca slice part.stl --output print.gcode.3mf
uv tool run pysl1c3r --json slicer orca slice part.stl --output full.gcode.3mf > full.json
```

Compact mode keeps estimates, warnings, file paths and selected settings.
For Orca, these include layer height, nozzle diameter, bed type and per-material
temperatures, wall count, infill density and support contact distance.
For Prusa FDM, the corresponding backend fields include bed and nozzle
temperatures, perimeters, fill density and support contact distance.
Prusa SLA exposes the effective exposure fields; Dragonfruit exposes the
layer height and build dimensions recorded in its slice job.
Omit `--compact` for the complete settings in `full.json`. Progress events
on stderr mark the start and completion of the engine operation. Check
the exit status to confirm the final file was saved.

### Orca AMS slots

Use one temperature to apply a common value or one per slot in profile
order. Explicit native options still override grouped options.

```sh
uv tool run pysl1c3r slicer orca slice first.stl second.stl \
  --printer 'Bambu Lab P1P 0.4 nozzle' --process '0.20mm Standard @BBL P1P' \
  --filament 'Generic PLA @BBL P1P' --filament 'Generic PETG @BBL P1P' \
  --filament-options '{"temperature":{"nozzle_temperature":[220,255]}}' \
  --options '{"curr_bed_type":"Textured PEI Plate","enable_prime_tower":true,"wipe_tower_y":[120],"filament_colour":["#FFFFFF","#FF99CC"]}' \
  --material-assignment '{"object_index":0,"filament_slot":1}' \
  --material-assignment '{"object_index":1,"filament_slot":2}'
```

### Finding and applying Orca settings

```sh
uv tool run pysl1c3r slicer orca settings-schema --group SupportOptions --search enable_support
uv tool run pysl1c3r slicer orca slice part.stl \
  --printer 'Bambu Lab X1 Carbon 0.4 nozzle' \
  --nozzle 0.4 --quality '0.20mm Standard @BBL X1C' --material 'Bambu PLA Basic @BBL X1C' \
  --bed-type 'Textured PEI Plate' --color '#FF99CC' --support-type 'tree(auto)' \
  --output part.gcode.3mf
```

Use `--nozzle` to check the selected profile's diameter. A mismatch stops the
operation. `--quality` and `--material` accept the same exact profile names
as `--process` and `--filament`. Repeat `--color` in filament order. Specifying a support type enables
supports and conflicts with `--no-supports`.

### Compare Orca configurations

```sh
printf '%s\n' '{"options":{"layer_height":0.16}}' > fine.json
uv tool run pysl1c3r --json slicer orca resolve-configuration part.stl
uv tool run pysl1c3r --json slicer orca resolve-configuration part.stl --compare fine.json
```

```python
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings

engine = OrcaSlicer()
model = Path("part.stl")
baseline = engine.resolve_configuration(model)
fine = OrcaSlicerBBLSliceSettings.model_validate_json(Path("fine.json").read_bytes())
variant = engine.resolve_configuration(model, settings=fine)
print(variant.conflicts, variant.effective.enable_support)
print(baseline.compare(variant).time_delta_s)
```

Each variant runs an estimate without exporting G-code. Deltas subtract
the baseline from the variant. The report lists the last source for
explicit options and profile identifiers. It leaves the origin of other
native values unspecified. Inspect `requested.model_fields_set` for the
actual request keys. A mismatch returns `CONFIGURATION_MISMATCH` and exit
status 1. Zero support weight alone does not indicate disabled supports.

### G-code layer previews

```python
from pathlib import Path
from pysl1c3r.utils.gcode import render_gcode_layer

png = render_gcode_layer(
    Path("print.gcode.3mf"), plate=1, layer=64, color_by="feature", legend=True
)
Path("supports.png").write_bytes(png)
```

The CLI defaults to feature colors and a legend below the plot. Green marks
support material, pink marks the support interface, and grey marks travel.
The legend lists only categories on the requested layer. Roles come from
slicer comments. Unlabelled extrusion appears as Unknown. The preview does
not assess whether supports are sufficient or removable.

Layers start at zero. A sliced 3MF with one plate is selected automatically.
For multiple plates, pass the one-based plate ID from the archive. A model-only
3MF must be sliced first. The Python defaults remain tool colors and no legend.
Width and height specify the plot size. The legend can extend the PNG.

### Inspect contact layers

```sh
uv tool run pysl1c3r --json tool gcode-analyze print.gcode.3mf --plate 1
uv tool run pysl1c3r --json tool support-analysis print.gcode.3mf --plate 1
uv tool run pysl1c3r tool gcode-preview print.gcode.3mf --plate 1 --layer 64 --layer 65 --no-travel --output layers.png
uv tool run pysl1c3r tool gcode-preview print.gcode --layer 64 --show support --show interface --no-travel --output contact.png
uv tool run pysl1c3r tool gcode-preview print.gcode.3mf --inspection-layers --no-travel --output inspection.png
uv tool run pysl1c3r --json tool gcode-preview print.gcode.3mf --inspection-layers --inspection-role support-interface --page-size 16 --output inspection.png
uv tool run pysl1c3r tool gcode-preview print.gcode --layer 64 --layer 65 --overlay --view isometric --color-by flow --output flow.png
```

Choose layers listed in your file. Repeated layers share a frame and a
legend. Each selected layer must contain a visible move. The grid supports
up to 32 layers and 16 megapixels of plot area. The section view projects
the selected layers onto XZ. Speed and flow use commanded mm/s and mm³/s.
Role filters depend on slicer annotations. Travel is controlled separately.

`toolpath_length_mm` sums segment lengths by layer and feature, including bridge
paths. Arcs are measured as chords between native move endpoints.
`inspection_layers` flags support interfaces, bridges and overhang perimeters
for review. Support analysis includes only support paths and interfaces.
An empty list cannot rule out unsupported islands. Removal access and bed
contact area are unavailable from these moves.
Filament length and extruded volume are also unavailable. The Python attributes
`extrusion_mm` and `critical_layers` remain available for compatibility.

Orca estimates also expose native warnings through `estimate.warnings`.
A slice combines matching native and stored warnings in `result.warnings`;
`sources` lists their origins. Warnings with different plates, codes, levels,
or messages remain separate. A bed and filament incompatibility
reported by Orca returns `BED_INCOMPATIBLE` in JSON error output.

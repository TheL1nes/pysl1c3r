<h1 align="center">pysl1c3r</h1>

<p align="center"><strong>Python bindings for 3D printing slicers.</strong></p>

<p align="center">
  <a href="https://dev.l1nes.com/pysl1c3r/">Documentation</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/guide/">User guide</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/api/">Python API</a>
</p>

Use PrusaSlicer, OrcaSlicer and Dragonfruit from Python to inspect models,
estimate material and print time, and prepare print files. Native bindings run
in the Python process; no slicer application or CLI subprocess is required.

The public Python API has 100% type completeness, checked with Pyright
(excluding external packages). Python code has 100% line coverage, enforced in
CI.

## Install

Python 3.12, 3.13 or 3.14 is required. Install from PyPI:

```bash
python -m pip install pysl1c3r
```

Wheels are provided for Linux x86_64 with glibc 2.39 or newer, macOS 26+
on Apple Silicon, and Windows x86_64.

See the [installation notes](https://dev.l1nes.com/pysl1c3r/guide/) for
platform support and build instructions.

## Quick start

```python
from pathlib import Path

from pysl1c3r import PrusaSlicer

slicer = PrusaSlicer()
model = Path("model.stl")
estimate = slicer.estimate(model)

print(f"Material: {estimate.material_g:.2f} g")
print(f"Estimated print time: {estimate.estimated_print_time:.0f} s")
```

Use `PrusaSlicerSLA`, `OrcaSlicer` or `DragonfruitSlicer` for the other
backends. Estimates include model and support material where available. Print
time is expressed in seconds, weight in grams and volume in millilitres.

## Automatic slicer selection

Use `Slicer()` for a 3MF with a printer profile. PrusaSlicer projects use
Prusa FDM or SLA. OrcaSlicer and Bambu Studio projects use Orca. The backend
reads the original project and applies only the overrides passed for this job.

```python
from pathlib import Path

from pysl1c3r import Slicer
from pysl1c3r.schemas.engines.auto import AutoSliceSettings

slicer = Slicer()
project = Path("project.3mf")
print(slicer.estimate(project).material_g)
result = slicer.slice(
    project,
    settings=AutoSliceSettings(perimeters=3, output_directory=Path(".")),
)
print(result.output_path)
```

For a mesh or a project without a printer, pass an exact profile name.
`technology` optionally checks the selection. It cannot identify a printer
on its own. Conflicting printers, unknown profiles and incompatible settings
raise an error before slicing.

```python
from pathlib import Path

from pysl1c3r import Slicer
from pysl1c3r.schemas.engines.auto import AutoSliceSettings

slicer = Slicer(printer="photon_mono_m7_max", technology="sla")
estimate = slicer.estimate(
    Path("model.stl"),
    settings=AutoSliceSettings(layer_height_mm=0.05, supports=True),
)
print(estimate.estimated_print_time)
```

For loose models, `Bambu Lab P1P` uses Prusa FDM, `Anycubic M7 Max` uses
Prusa SLA, and `photon_mono_m7_max` and `sonic_mega_8k_v2` use Dragonfruit.
Orca handles its bundled profiles, including `Prusa CORE One 0.4 nozzle`.
If the printer's default material or process is unavailable, supply a compatible
`material_profile` or `process_profile` in `AutoSliceSettings`.

For interactive help and the available Orca settings:

```python
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings

help(OrcaSlicer)
help(OrcaSlicer.validate_configuration)
print(OrcaSlicerBBLSliceSettings.model_json_schema())
```

`validate_configuration` returns errors and skipped checks without slicing.
Check both before proceeding: a skipped check has not confirmed printability.
Native errors retain the slicer's detail in `NativeSlicerError.detail`.

## What you can do

The CLI uses the printer presets shipped with the pinned OrcaSlicer and
PrusaSlicer releases. Pass the exact preset name, including the nozzle.
For names shared by both slicers, auto uses the project source when present
and otherwise prefers OrcaSlicer. Select a backend explicitly to override
that preference. If a vendor omits a usable default, specify the process
and material. A different printer in a 3MF must be changed in the project.

```bash
uv tool run pysl1c3r tool printers H2C
uv tool run pysl1c3r slicer auto estimate model.stl --printer "Bambu Lab H2C 0.4 nozzle"
uv tool run pysl1c3r slicer prusa-fdm estimate model.stl --printer-profile "Original Prusa MINI & MINI+"
uv tool run pysl1c3r slicer auto estimate model.stl --printer "Original Prusa SL1S SPEED" --material-profile "Prusament Resin Tough Prusa Orange @0.05 SL1S"
```

For `thumbnail` and `3mf-preview`, omit `--output` to write the image in
the current directory, or pass a directory or a new file path. Existing
files are preserved. `3mf-estimate` writes JSON to standard output.

```bash
uv tool run pysl1c3r tool repair model.stl --output repaired.stl
uv tool run pysl1c3r tool inspect-3mf project.3mf
uv tool run pysl1c3r tool validate-geometry model.stl
uv tool run pysl1c3r tool info model.stl
uv tool run pysl1c3r tool auto-orient model.stl --output oriented.stl
uv tool run pysl1c3r tool thumbnail model.stl --output thumbnail.png --model-color 255 0 0 --background 255 255 255 0
uv tool run pysl1c3r tool thumbnail project.3mf --output colored.png --material-colors
uv tool run pysl1c3r tool gcode-preview model.gcode --layer 0 --output layer.png
uv tool run pysl1c3r tool 3mf-preview project.3mf --index 0 --output embedded.png
uv tool run pysl1c3r tool 3mf-set-preview project.3mf thumbnail.png --output with-preview.3mf
uv tool run pysl1c3r tool 3mf-estimate project.3mf
uv tool run pysl1c3r tool 3mf-set-estimate project.3mf estimates.json --output with-estimate.3mf
uv tool run pysl1c3r tool normalize-3mf project.3mf --output normalized.3mf
uv tool run pysl1c3r tool paint-3mf project.3mf --output painted.3mf --model-path 3D/3dmodel.model --object-id 1 --triangle 0 --material-slot 1
uv tool run pysl1c3r slicer auto estimate model.stl --printer photon_mono_m7_max --layer-height 0.05
uv tool run pysl1c3r slicer auto estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --layer-height 0.2
uv tool run pysl1c3r slicer auto estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --infill-density 15 --perimeters 3 --supports
uv tool run pysl1c3r slicer auto estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --material-profile "Prusament PLA @CORE One" --process-profile "0.20mm SPEED @CORE One 0.4"
uv tool run pysl1c3r slicer auto create-project project.json --printer "Bambu Lab A1 0.4 nozzle" --output project.3mf
uv tool run pysl1c3r slicer orca create-project project.json --output project.3mf
uv tool run pysl1c3r slicer orca estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --filament "Prusament PLA @CORE One" --layer-height 0.2
uv tool run pysl1c3r slicer orca estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --filament "Prusament PLA @CORE One" --process "0.20mm SPEED @CORE One 0.4" --sparse-infill-density 15% --wall-loops 3 --supports
uv tool run pysl1c3r slicer orca estimate model.stl --material-assignment '{"object_index":0,"filament_slot":1}'
uv tool run pysl1c3r slicer orca estimate model.stl --options '{"top_shell_layers":3}'
uv tool run pysl1c3r slicer orca estimate model.stl --process-options '{"layers_and_perimeters":{"wall_loops":3}}' --filament-options '{"temperature":{"nozzle_temperature":[215]}}'
uv tool run pysl1c3r slicer orca estimate model.stl --transform '{"scale":0.5}'
uv tool run pysl1c3r slicer prusa-fdm estimate model.stl --printer-profile "Bambu Lab P1P" --layer-height 0.2
uv tool run pysl1c3r slicer prusa-fdm estimate model.stl --fill-density 15 --perimeters 3 --supports
uv tool run pysl1c3r slicer prusa-fdm estimate model.stl --options '{"top_solid_layers":3}'
uv tool run pysl1c3r slicer prusa-fdm slice model.stl --gcode-options '{"layer_gcode":"; layer change"}'
uv tool run pysl1c3r slicer prusa-sla estimate model.stl
uv tool run pysl1c3r slicer prusa-sla estimate model.stl --supports
uv tool run pysl1c3r slicer dragonfruit estimate model.stl --layer-height-mm 0.05 --exposure-time-s 2.5
uv tool run pysl1c3r slicer dragonfruit slice model.stl --width-px 128 --height-px 128 --source-width-px 128 --source-height-px 128
uv tool run pysl1c3r slicer dragonfruit slice model.stl --job '{"mirror_x":true}'
uv tool run pysl1c3r slicer prusa-fdm slice model.stl --settings settings.json
uv tool run pysl1c3r slicer prusa-fdm settings-schema
```

Paint paths, object IDs and available previews can be obtained from `tool inspect-3mf`.
Its `settings_sources` also identifies Prusa or Orca/Bambu settings when no
printer is recorded. Painting requires the selected material slot to exist.
The auto backend selects
a slicer using the supplied printer or a printer recorded in the 3MF project.
For standalone models it uses the printer's available default profiles; for
projects it preserves the saved settings. It rejects conflicting printer and
technology information. If a printer has no default material or process
profile, supply it explicitly with `--material-profile` or `--process-profile`.
`auto create-project --printer` records the selected printer in the new 3MF.
For a Prusa project without material data, supply `--material-profile` when
estimating it.
Some Bambu Studio projects contain values rejected by Orca's configuration
validation, such as a negative `raft_first_layer_expansion`. The error is
reported and the saved value is preserved.
When combining Prusa projects, provide a printer profile in each project or
omit it from all of them; mixing the two would override saved printer settings.
FDM auto settings also accept `--infill-density` and `--perimeters`; all auto
backends accept `--supports` or `--no-supports`. FDM-only settings are rejected
for SLA printers.

Prusa and Orca accept `--options` as an inline JSON object validated with the
same `PrintOptions` model used by Python. Orca also accepts `--process-options`
and `--filament-options` using its existing grouped models. Dragonfruit accepts `--job` using its
`SliceJob` model. Prusa and Orca accept `--transform` with their existing
`TransformOptions` model. Use `settings-schema` to inspect available fields. Named
flags override matching fields from `--settings` and inline JSON. Unknown fields
in settings and project files are rejected instead of being silently ignored.
Prusa FDM accepts `--gcode-options` using its `GcodeMiscOptions` model.
Orca's repeatable `--material-assignment` takes an `OrcaMaterialAssignment`
JSON object: `object_index` and optional `part_index` start at zero, while
`filament_slot` starts at one.
For 3MF projects, `--material-colors` renders assigned filament colors and painted surfaces.
`3mf-estimate` returns `null` when the project has no saved slice metadata,
as is common for an unsliced PrusaSlicer project.
`3mf-set-estimate` updates existing Orca or Bambu slice metadata using a JSON
array, for example `[{"plate_id":1,"estimated_print_time":42,"material_g":3}]`.
Omitted values are preserved; an explicit `null` removes a saved value.
Duplicate plate IDs or material slots are rejected as ambiguous.

Named options override the settings file. The settings file contains JSON
validated by the same Pydantic model as the Python API, including options not
exposed as individual CLI flags. Available slicers are `orca`, `prusa-fdm`, `prusa-sla` and
`dragonfruit`. Results are printed as JSON.

For example, set the Prusa FDM layer height and output directory:

```bash
printf '%s\n' '{"output":".","layers_and_perimeters_options":{"layer_height":0.2}}' > settings.json
uv tool run pysl1c3r slicer prusa-fdm slice model.stl --settings settings.json
```

Each explicit backend supports the following operations. This Orca example
selects compatible printer and filament profiles. Slicing writes to the
backend's default output directory unless settings specify another one.

```bash
uv tool run pysl1c3r slicer orca info model.stl
uv tool run pysl1c3r slicer orca validate-configuration model.stl --printer "Prusa CORE One 0.4 nozzle" --filament "Prusament PLA @CORE One" --process "0.20mm SPEED @CORE One 0.4"
uv tool run pysl1c3r slicer orca estimate model.stl --printer "Prusa CORE One 0.4 nozzle" --filament "Prusament PLA @CORE One" --process "0.20mm SPEED @CORE One 0.4"
uv tool run pysl1c3r slicer orca slice model.stl --printer "Prusa CORE One 0.4 nozzle" --filament "Prusament PLA @CORE One" --process "0.20mm SPEED @CORE One 0.4"
uv tool run pysl1c3r slicer orca export-project model.stl --output exported.3mf
uv tool run pysl1c3r slicer orca settings-schema
```

The following examples cover the common operations of Prusa FDM, Prusa SLA and
Dragonfruit:

```bash
uv tool run pysl1c3r slicer prusa-fdm info model.stl
uv tool run pysl1c3r slicer prusa-fdm validate-configuration model.stl
uv tool run pysl1c3r slicer prusa-fdm estimate model.stl
uv tool run pysl1c3r slicer prusa-fdm slice model.stl
uv tool run pysl1c3r slicer prusa-fdm export-project model.stl --output prusa-fdm.3mf
uv tool run pysl1c3r slicer prusa-fdm settings-schema
uv tool run pysl1c3r slicer prusa-sla info model.stl
uv tool run pysl1c3r slicer prusa-sla validate-configuration model.stl
uv tool run pysl1c3r slicer prusa-sla estimate model.stl
uv tool run pysl1c3r slicer prusa-sla slice model.stl
uv tool run pysl1c3r slicer prusa-sla export-project model.stl --output prusa-sla.3mf
uv tool run pysl1c3r slicer prusa-sla settings-schema
uv tool run pysl1c3r slicer dragonfruit info model.stl
uv tool run pysl1c3r slicer dragonfruit validate-configuration model.stl
uv tool run pysl1c3r slicer dragonfruit estimate model.stl
uv tool run pysl1c3r slicer dragonfruit slice model.stl
uv tool run pysl1c3r slicer dragonfruit export-project model.stl --output dragonfruit.3mf
uv tool run pysl1c3r slicer dragonfruit settings-schema
```

Dragonfruit can also extract a range of SLA layers. The end of the range is
exclusive, and the optional `--step` follows Python's `range` semantics:

```bash
uv tool run pysl1c3r slicer dragonfruit preview-layers print.ctb --start 1 --stop 4 --output-directory .
```

For `slicer auto`, pass a supported `--printer` or use a 3MF project with a
supported printer profile. The optional `--technology` checks for conflicts.

```bash
uv tool run pysl1c3r slicer auto info model.stl --printer photon_mono_m7_max
uv tool run pysl1c3r slicer auto validate-configuration model.stl --printer photon_mono_m7_max
uv tool run pysl1c3r slicer auto estimate model.stl --printer photon_mono_m7_max
uv tool run pysl1c3r slicer auto slice model.stl --printer photon_mono_m7_max
uv tool run pysl1c3r slicer auto export-project model.stl --printer photon_mono_m7_max --output exported.3mf
uv tool run pysl1c3r slicer auto estimate project.3mf
uv tool run pysl1c3r slicer auto validate-configuration project.3mf --plate-id 1
```

Project creation is supported by Orca and Prusa FDM. For example:

```bash
printf '%s\n' '{"plates":[{"plate_id":1,"objects":[{"parts":[{"file_path":"model.stl"}]}]}]}' > project.json
uv tool run pysl1c3r slicer orca create-project project.json --output project.3mf
uv tool run pysl1c3r slicer prusa-fdm create-project project.json --output prusa-project.3mf
```

- Slice FDM and SLA models, or estimate material and time without exporting a print file.
- Inspect and validate models and printer configurations before slicing.
- Read, create and modify supported 3MF projects, including plates and materials.
- Generate model, G-code and supported SLA archive previews.

The [user guide](https://dev.l1nes.com/pysl1c3r/guide/) covers examples,
supported formats, backend differences and limitations. The
[API overview](https://dev.l1nes.com/pysl1c3r/api/) describes settings and results.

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

## License

AGPL-3.0-or-later. Native backends and dependencies include their own license
notices, which are included in the wheel.

This software is based in part on the work of the Independent JPEG Group.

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

## What you can do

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

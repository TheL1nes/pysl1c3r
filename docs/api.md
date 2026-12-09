# Python API

This page describes the 0.7.1 interface. The compatibility policy for 1.0 is
being established separately; inclusion here does not yet promise stability.
Engine operations are synchronous; file inputs use `pathlib.Path`.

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

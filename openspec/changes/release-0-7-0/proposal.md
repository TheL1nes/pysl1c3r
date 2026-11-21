# Release 0.7.0

## Why

The library needs consistent support for 3MF projects, multiple materials and plates, validation and previews. These requirements describe the planned 0.7.0 release, not functionality that is already implemented.

## What Changes

- Add 3MF project inspection, creation from models and normalization, print validation and explicit model repair.
- Support typed painting of model regions with material and color assignments and preserve those assignments in supported 3MF projects.
- Extend multi-material and multi-plate handling, profiles, orientation, supports, estimates and previews.
- Measure resource use, update native slicers and integrate UVTools in the Python process without a CLI.
- **BREAKING**: rename the package and distribution to `pysl1c3r`; the compatibility and migration policy must be decided before the rename.

## Capabilities

### New Capabilities

- `3mf-inspection`: inspect projects, plates, materials, colors and metadata.
- `3mf-normalization`: create and normalize projects, preserve painted regions and report unsupported or lost data.
- `model-validation-and-repair`: validate models and printer configurations and explicitly repair models.
- `orca-multimaterial-multiplate`: OrcaSlicer material feeders and multiple plates.
- `prusaslicer-multiplate`: multiple PrusaSlicer plates.
- `printer-material-profiles`: explicit, verified printer and material profiles.
- `orientation-and-arrangement`: model orientation and placement.
- `support-generation`: FDM and SLA support generation and evaluation.
- `estimate-accuracy`: print time and material consumption estimates.
- `slicer-previews`: model, layer and G-code previews.
- `runtime-resources`: resource measurements and continuous operation.
- `uvtools-native-binding`: in-process access to SLA archives through UVTools.
- `native-backends`: versions, builds and distribution of native slicers.
- `python-package`: package name and public contract.

### Modified Capabilities

None: there are no existing specifications recognized by OpenSpec.

## Impact

The change affects Pydantic schemas, existing abstractions and wrappers, bindings, native sources, generators, tests, CI and Linux/macOS distributions. Planned requirements must be checked against the actual capabilities of each engine and file format.

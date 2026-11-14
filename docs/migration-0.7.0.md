# Migrating to pysl1c3r 0.7.0

Version 0.7.0 changes the distribution name from `slicer-engine` to `pysl1c3r` and the Python import package from `slicer_engine` to `pysl1c3r`. Update dependency declarations and install `pysl1c3r==0.7.0` from your configured package index.

Replace imports, including imports from submodules:

```python
# Before
from slicer_engine import OrcaSlicer
from slicer_engine.schemas.engines.estimate import PrintEstimate

# After
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.estimate import PrintEstimate
```

The renamed distribution does not provide a `slicer_engine` compatibility package. Package managers treat the two distribution names as separate projects: installing `pysl1c3r` does not upgrade or remove `slicer-engine`. Remove the old dependency and uninstall the old distribution when no other application in that environment needs it. Existing deployments can remain on their pinned 0.6.x version while migrating.

Public slicer class names, typed settings, result models and FDM/SLA separation are retained. Build environment variables such as `SLICER_ENGINE_BACKEND` and `SLICER_ENGINE_NATIVE_DIRECTORY` keep their existing names. Native archives use the new package paths and `pysl1c3r-native-*` registry names; rebuild them for 0.7.0 rather than reusing archives containing `slicer_engine` paths. The GitLab repository URL remains unchanged.

## Estimate configuration and timing

Prusa FDM/SLA, Orca and Dragonfruit estimates include a typed `settings` snapshot and numeric-second `calculation_time`. Prusa returns `PrusaEstimateResult`, Orca returns `OrcaEstimateResult`, and Dragonfruit returns `DragonfruitEstimateResult`; all retain their existing consumption fields. Prusa and Orca snapshots contain resolved global print options. They do not include project geometry, per-object overrides or the requested transform sequence, which must be retained separately. The native job duration excludes Python-side validation and result conversion. The `slice()` result structure remains unchanged.

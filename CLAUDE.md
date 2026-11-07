# slicer-engine

Read `AGENTS.md`. Adapt integrations to the existing library's abstractions and concrete types.

Prusa FDM/SLA and Orca FDM use synchronous pybind11 bindings to libslic3r. DragonFruit SLA uses PyO3 bindings to Rust. Keep `BaseSlicer.slice → _before_slice → _slice`, its validator and generic parameters. Wrappers delegate to components based on `BaseSlicer`, `BaseModelInfo` and `BaseProjectExporter`. Prusa retains independent FDM/SLA classes and shared `common` components.

Configuration uses existing profiles and grouped settings, plus explicit `PrintOptions` models. Raw JSON belongs only at the native transport boundary. Model fields, defaults, enums and bounds reflect native definitions. Python imports belong at module level; every changed module defines `__all__`.

Use `src/slicer_engine`, `src/native`, `src/tests` and `scripts`. Binding extensions and declarations live beside their Python engine wrappers. AppImages, subprocess slicers and UVTools are not used at runtime.

Build and verify using `scripts/build_wheel.sh`, `scripts/build_local_tests.sh` and `scripts/run_local_tests.sh`. Run Ruff, Pyright and import-linter as well as tests of the installed wheel. Keep the 100% coverage gate; abstract declarations are excluded.

DragonFruit estimate and slice share `DragonfruitSliceSettings`. Its nested estimate settings and explicit job geometry resolve through the slicer component; do not add backend-specific generics to `BaseSlicer`.

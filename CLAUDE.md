# slicer-engine

Read `AGENTS.md`. Adapt integrations to the existing library's abstractions and concrete types.

Prusa FDM/SLA and Orca FDM use synchronous pybind11 bindings to libslic3r. DragonFruit SLA uses PyO3 bindings to Rust. Keep `BaseSlicer.slice → _before_slice → _slice`, its validator and generic parameters. Wrappers delegate to components based on `BaseSlicer`, `BaseModelInfo` and `BaseProjectExporter`. Prusa retains independent FDM/SLA classes and shared `common` components.

Configuration uses existing profiles and grouped settings, plus explicit `PrintOptions` models. Raw JSON belongs only at the native transport boundary. Model fields, defaults, enums and bounds reflect native definitions. Python imports belong at module level; every changed module defines `__all__`.

Use `src/slicer_engine`, `src/native`, `src/tests` and `scripts`. Binding extensions and declarations live beside their Python engine wrappers. AppImages, subprocess slicers and UVTools are not used at runtime.

Build and verify using `scripts/build_wheel.sh` and `scripts/run_local_tests.sh path/to/wheel.whl`. These commands run natively on Linux and macOS; do not introduce a Docker requirement. Windows is outside the current scope. Native macOS execution must be verified on a Mac before claiming support. Run Ruff, Pyright and import-linter as well as tests of the installed wheel. Keep the 100% coverage gate; abstract declarations are excluded.

DragonFruit estimate and slice share `DragonfruitSliceSettings`. Its nested estimate settings and explicit job geometry resolve through the slicer component; do not add backend-specific generics to `BaseSlicer`.

Native schema generators live in `scripts/<slicer>/generate_schemas`. They read ConfigDef and native C++/Rust structures and emit only explicit Pydantic models in `input.py` and `output.py`. Do not add CLI parsing, compiler-diagnostic type probes or dynamically created Pydantic models. Generated native transport models complement the existing public wrapper models; preserve engine interfaces and base abstractions.

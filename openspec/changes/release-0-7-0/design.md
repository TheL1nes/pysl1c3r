# Release 0.7.0 design

## Context

See `proposal.md` for the scope and `specs/` for the required behavior.

## Goals / Non-Goals

Extend the existing library while retaining its abstractions, typed models, generators and backend separation. Windows support and implementing new slicers are out of scope.

## Decisions

- Wrappers continue to delegate to slicer, model-information and project-export components. Operations use in-process native bindings, without slicer CLIs. External slicer processes would complicate distribution and conflict with the selected direction.
- Pydantic models describe projects and results explicitly. Missing information is not replaced with values that pretend to be measurements. Repair and normalization write a separate result and report losses.
- Create 3MF projects through the existing project-export abstractions using typed objects, plates, transforms, material slots and settings. Verify generated projects with the target slicer; report unsupported data without silently dropping it.
- Represent paint as typed assignments to explicit model regions, preserving existing geometry and unrelated paint. Map assignments to the target slicer’s 3MF representation and explicitly report unsupported or ambiguous mappings; do not assume visual colors alone assign print materials.
- FDM and SLA retain separate settings and flows consistent with existing abstractions. Plate, support and material capabilities must be established per backend.
- UVTools is a .NET library: investigate a Native AOT shared library exposing a C ABI, bridged through pybind11. If infeasible, evaluate in-process hostfxr and its dependencies. A CLI or separate process does not meet the requirement.
- Verify stable upstream versions, licenses, patches, schema generators and profile compatibility when updating engines. Preserve STEP support and per-backend builds.
- Rename the distribution and Python package to `pysl1c3r`. Establish a compatibility and migration policy before implementing the rename. Retain `src/native`, `src/tests` and `scripts`.
- Timeout and cancellation claims must match the actual native implementation. Do not promise forced in-process cancellation when unavailable; process isolation can be an explicit application-level option.

## Risks / Trade-offs

- 3MF conversion can lose semantics: report preserved and lost data and test real slicer projects.
- Slicers differ in results and plate support: compare with upstream, report unsupported features and retain regression tests.
- UVTools/.NET can increase package size and memory: prototype and measure size, startup and memory on Linux and macOS before choosing distribution details.
- The rename and backend upgrades can break integrations: document migration, test the API and retain the previous release as a rollback option.

## Migration Plan

Implement and test the capabilities in separate changes. Before release, verify imports, sources, licenses, packages and artifacts on Linux x86_64 and macOS arm64. Publish 0.7.0 after its acceptance criteria pass; consumers can remain on the previous release if necessary.

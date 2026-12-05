# Tasks

## 1. 3MF inspection

- [x] 1.1 Add typed project, plate, object and transform models; verify against Bambu and Prusa 3MF fixtures.
- [x] 1.2 Expose materials, colors, printer metadata, thumbnails and saved estimates; test absent and conflicting metadata.
- [x] 1.3 Reject malformed and unsafe archives and test bounded resource use; document inspection and its limitations.

## 2. Model validation and repair

- [x] 2.1 Implement typed geometry findings and skipped-check reporting; test damaged and valid meshes without slicing.
- [x] 2.2 Validate models against FDM and SLA configurations; test dimensions and incompatible settings.
- [x] 2.3 Implement opt-in repair to a separate file with a change report; test preservation of the original and document supported repairs.

## 3. Materials and plates

- [x] 3.1 Implement typed Orca material slots, assignments and purge settings; verify a multi-material project against upstream.
- [x] 3.2 Implement Orca plate selection and per-plate and per-material results; test multi-plate and single-plate regressions.
- [x] 3.3 Implement Prusa plate selection within actual FDM and SLA capabilities; test supported paths and explicit unsupported errors.
- [x] 3.4 Document material and plate support and verify examples against the public API.

## 4. Profiles, orientation and supports

- [x] 4.1 Verify manufacturer sources and implement explicit CORE One+, Prusament PLA, Photon Mono M7 Max and Sonic Mega 8K V2 profiles; test values and provenance.
- [x] 4.2 Expose auto-orientation, Z rotation and centering in the requested order; test transforms and bounds.
- [x] 4.3 Implement plate arrangement and explicit placement failures; test multiple objects and insufficient volume.
- [x] 4.4 Validate FDM and SLA support settings, painted regions, islands and collisions; add real-model regressions including Sappho.
- [x] 4.5 Compare estimated supports with exported geometry and document known limitations.

## 5. Estimates and previews

- [x] 5.1 Verify numeric-second time fields and material attribution against upstream results without exporting G-code; document precision and unavailable values.
- [x] 5.2 Expose embedded thumbnails and generated model PNGs; test their provenance and image output.
- [x] 5.3 Implement supported archive layer range previews; test range boundaries and output images.
- [x] 5.4 Render G-code previews with available move and material distinctions; test representative layers and document the API.

## 6. 3MF creation, painting and normalization

- [x] 6.1 Normalize supported Bambu projects for target slicers, preserving geometry, transforms, assignments and settings where supported; test real projects.
- [x] 6.2 Report unsupported and lost data, preserve the source and document conversion limitations; test round trips and loss reporting.
- [x] 6.3 Create 3MF projects from one or more models with typed objects, parts, transforms, plates, material slots and printer settings; verify generated projects in supported target slicers.
- [x] 6.4 Apply, replace and remove typed filament assignments on explicit model regions; use configured filament colors and test multiple materials, boundaries and invalid assignments without altering unrelated regions.
- [ ] 6.5 Export painted projects in supported slicer formats and verify paint, material assignments, geometry and plates by round trip; report unsupported or ambiguous mappings.
- [ ] 6.6 Document and test project creation and painting APIs, including missing inputs, unsupported capabilities and preservation of source files.

## 7. Native versions and UVTools

- [ ] 7.1 Verify and pin stable PrusaSlicer, OrcaSlicer and Dragonfruit revisions and licenses; test generated schemas, native patches and STEP support.
- [ ] 7.2 Build and test backend-specific artifacts on Linux x86_64 and macOS arm64; document reproducible builds.
  - Complete [macOS CI validation](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/work_items/5), including STEP and support tests. Once ARM64 verification passes, require the macOS test job and enable publication of its wheel. Intel remains unverified; physical print measurements are not a wrapper acceptance condition.
- [ ] 7.3 Prototype UVTools Native AOT with C ABI and pybind11; test archive access on Linux and macOS and record package size, startup time and memory.
- [ ] 7.4 If Native AOT is infeasible, evaluate in-process hostfxr; document the selected approach and its runtime dependencies.
- [ ] 7.5 Implement typed archive metadata, time, layers, previews, diagnostics, conversion and explicit repair for supported formats; test originals remain unchanged and document limitations.

## 8. Runtime and package migration

- [ ] 8.1 Benchmark cold and warm timing, CPU, peak RSS and 30 consecutive runs on Linux and macOS; record workloads, errors and recovery behavior.
- [ ] 8.2 Document and test supported thread, cancellation and timeout behavior without claiming unsafe native cancellation.
- [ ] 8.3 Decide and document compatibility for existing imports, then rename the distribution and package to `pysl1c3r`; test installation, imports and native bindings.
- [ ] 8.4 Update documentation and migration examples; verify the existing typed abstractions and FDM/SLA separation remain intact.

## 9. Release integration

- [ ] 9.1 Run integrated real-model and project regressions across supported backends and platforms; record results and unresolved limitations.
- [ ] 9.2 Verify release packages, licenses, migrations and per-platform artifacts before preparing version 0.7.0.

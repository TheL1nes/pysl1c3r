# Tasks

## 1. 3MF inspection

- [ ] 1.1 Add typed project, plate, object and transform models; verify against Bambu and Prusa 3MF fixtures.
- [ ] 1.2 Expose materials, colors, printer metadata, thumbnails and saved estimates; test absent and conflicting metadata.
- [ ] 1.3 Reject malformed and unsafe archives and test bounded resource use; document inspection and its limitations.

## 2. Model validation and repair

- [ ] 2.1 Implement typed geometry findings and skipped-check reporting; test damaged and valid meshes without slicing.
- [x] 2.2 Validate models against FDM and SLA configurations; test dimensions and incompatible settings.
- [x] 2.3 Implement opt-in repair to a separate file with a change report; test preservation of the original and document supported repairs.

## 3. Materials and plates

- [ ] 3.1 Implement typed Orca material slots, assignments and purge settings; verify a multi-material project against upstream.
- [x] 3.2 Implement Orca plate selection and per-plate and per-material results; test multi-plate and single-plate regressions.
- [x] 3.3 Implement Prusa plate selection within actual FDM and SLA capabilities; test supported paths and explicit unsupported errors.
- [x] 3.4 Document material and plate support and verify examples against the public API.

## 4. Profiles, orientation and supports

- [ ] 4.1 Verify manufacturer sources and implement explicit CORE One+, Prusament PLA, Photon Mono M7 Max and Sonic Mega 8K V2 profiles; test values and provenance.
- [x] 4.2 Expose auto-orientation, Z rotation and centering in the requested order; test transforms and bounds.
- [x] 4.3 Implement plate arrangement and explicit placement failures; test multiple objects and insufficient volume.
- [ ] 4.4 Validate FDM and SLA support settings, painted regions, islands and collisions; add real-model regressions including Sappho.
- [ ] 4.5 Compare estimated supports with exported geometry and document known limitations.

## 5. Estimates and previews

- [ ] 5.1 Verify numeric-second time fields and material attribution against upstream results without exporting G-code; document precision and unavailable values.
  - PrusaSlicer 2.9.7 comparison: 11 of 12 cases passed the existing tolerances; investigate the supported `cap.stl` SLA discrepancy documented in `docs/prusa-2.9.7-estimate-comparison.md`.
  - In six diagnostic runs, fast estimation and rasterization agreed when reusing the same sliced geometry. Independent `cap.stl` runs with two threads had matching support points but different support-tree meshes. Four experimental runs matched after serializing the support-tree routing step; its exact mechanism remains unconfirmed.
  - The Prusa binding now runs that default-tree routing step sequentially and has a real-model regression comparing one and two threads. Three branching-tree estimates varied even with one thread. Isolated experiments showed that the process-wide C random state can affect this model's branching estimate; see [issue #9](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/9). Comparisons for other configurations and upstream releases remain open.
- [x] 5.2 Expose embedded thumbnails and generated model PNGs; test their provenance and image output.
- [x] 5.3 Implement supported archive layer range previews; test range boundaries and output images.
- [x] 5.4 Render G-code previews with available move and material distinctions; test representative layers and document the API.

## 6. 3MF normalization

- [x] 6.1 Normalize supported Bambu projects for target slicers, preserving geometry, transforms, assignments and settings where supported; test real projects.
- [x] 6.2 Report unsupported and lost data, preserve the source and document conversion limitations; test round trips and loss reporting.

## 7. Native versions and UVTools

- [ ] 7.1 Verify and pin stable PrusaSlicer, OrcaSlicer and Dragonfruit revisions and licenses; test generated schemas, native patches and STEP support.
- [ ] 7.2 Build and test backend-specific artifacts on Linux x86_64 and macOS arm64; document reproducible builds.
- [x] 7.3 Prototype UVTools Native AOT with C ABI and pybind11; test archive access on Linux and macOS and record package size, startup time and memory.
- [x] 7.4 If Native AOT is infeasible, evaluate in-process hostfxr; document the selected approach and its runtime dependencies.
- [x] 7.5 Implement typed archive metadata, time, layers, previews, diagnostics, conversion and explicit repair for supported formats; test originals remain unchanged and document limitations.

## 8. Runtime and package migration

- [x] 8.1 Benchmark cold and warm timing, CPU, peak RSS and 30 consecutive runs on Linux and macOS; record workloads, errors and recovery behavior.
- [x] 8.2 Document and test supported thread, cancellation and timeout behavior without claiming unsafe native cancellation.
- [ ] 8.3 Decide and document compatibility for existing imports, then rename the distribution and package to `pysl1c3r`; test installation, imports and native bindings.
- [ ] 8.4 Update documentation and migration examples; verify the existing typed abstractions and FDM/SLA separation remain intact.

## 9. Release integration

- [ ] 9.1 Run integrated real-model and project regressions across supported backends and platforms; record results and unresolved limitations.
- [ ] 9.2 Verify release packages, licenses, migrations and per-platform artifacts before preparing version 0.7.0.

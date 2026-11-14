# Tasks

## 1. 3MF inspection

- [x] 1.1 Add typed project, plate, object and transform models; verify against Bambu and Prusa 3MF fixtures.
- [x] 1.2 Expose materials, colors, printer metadata, thumbnails and saved estimates; test absent and conflicting metadata.
- [x] 1.3 Reject malformed and unsafe archives and test bounded resource use; document inspection and its limitations.

## 2. Model validation and repair

- [x] 2.1 Implement typed geometry findings and skipped-check reporting; test damaged and valid meshes without slicing.
  - STL and loaded 3MF, OBJ and STEP model parts have typed mesh diagnostics. An optional check detects intersections between transformed surfaces, but STEP CAD topology and full inter-part collisions, including containment, are not checked.
- [x] 2.2 Validate models against FDM and SLA configurations; test dimensions and incompatible settings.
- [x] 2.3 Implement opt-in repair to a separate file with a change report; test preservation of the original and document supported repairs.

## 3. Materials and plates

- [ ] 3.1 Implement typed Orca material slots, assignments and purge settings; verify a multi-material project against upstream.
  - Filament selections from process presets and explicit options are checked against configured profiles or the supplied diameter list. Model validation also checks object, part, painted-region, layer-range and feature-specific assignments after overrides; modifier checks use bounding-box overlap rather than exact intersection.
  - Common per-filament option lists now map values to profiles in order; real two-filament estimates and G-code verify densities and nozzle temperatures on Linux and macOS 27.
  - Per-slot filament options override common options without changing other profiles. A two-filament estimate checks that changing only the second density changes its weight while preserving the first slot and second-slot volume; see the README example.
  - An official Orca 2.5 comparison of the painted multi-plate fixture remains inconclusive: the original project is rejected by the CLI, and a modified copy produced different effective settings. See `docs/orca-2.5.0-estimate-comparison.md`.
  - A separate two-filament overhang with supports assigned to the second slot matches official Orca 2.5 G-code totals and time after explicitly aligning purge and retraction settings. The painted project comparison still has an unresolved time difference and unverified per-role attribution.
  - On that overhang, support plus interface volume and flushing per filament match the corresponding official G-code extrusion within 0.00001 ml.
  - Four per-filament masses and volumes on each plate of the real project match the official footer after further overrides. Toolpath placement and time still differ; full per-role accuracy remains unverified.
  - Official G-code model, prime-tower and flush extrusion was compared by filament on both plates. The largest measured model difference was 0.0001241 ml on macOS; flushing matched within 0.00001 ml using Orca's nozzle-residue attribution. On the second plate, automatic support and interface extrusion matched the estimate within 0.00001 ml with both assigned to filament 2 and with the interface assigned to filament 3; other support configurations remain unverified.
  - Changing the reference tower position in a diagnostic first-plate run reduced the rounded time difference from about 19 s to about 1.3 s while preserving rounded material totals. Placement and settings were different, so time equivalence remains unproven.
  - On each real-project plate, the in-memory estimate matches the wrapper's full-export time within 0.01 s on Linux and macOS 27. The official CLI uses different placement, so its time comparison remains open.
  - Artificial native bed rectangles aligned observed model paths with the official exports. The first plate's time matched within G-code rounding; the second differed by 1.404 s, exceeding the 1.01 s comparison tolerance. Bed dimensions and some generated commands differ, so time equivalence remains unproven.
  - Explicit XY centers now let the real-project regression use the actual 256 × 256 mm printer bed and the official exports’ measured model positions. Local Linux and macOS 27 estimates and exports passed the existing bounds; the second plate still uses a 2 s bound and retains its documented wipe-path difference. General upstream time equivalence remains open.
- [x] 3.2 Implement Orca plate selection and per-plate and per-material results; test multi-plate and single-plate regressions.
- [x] 3.3 Implement Prusa plate selection within actual FDM and SLA capabilities; test supported paths and explicit unsupported errors.
- [x] 3.4 Document material and plate support and verify examples against the public API.

## 4. Profiles, orientation and supports

- [ ] 4.1 Verify manufacturer sources and implement explicit CORE One+, Prusament PLA, Photon Mono M7 Max and Sonic Mega 8K V2 profiles; test values and provenance.
  - The Prusa CORE One/One+, 0.20 mm SPEED and Prusament PLA profiles are generated through PrusaSlicer 2.9.7's native bundle loader. Linux and macOS generation produced identical files; a Linux estimate matched the official macOS export within G-code rounding. Source hashes and the regression are documented in `docs/core-one-profile-comparison.md`. The unresolved resin and Orca-equivalence requirements below remain open.
  - Orca's CORE One MMU3 0.4 mm, MMU3 0.20 mm SPEED and Prusament PLA presets passed a two-object, two-filament estimate and export regression on Linux and macOS 27. The output includes both tool changes and wipe-tower usage; equivalence to Prusa's CORE One+ profile and physical printer behavior remain unverified.
  - Pinned Prusa and Orca profile sources are recorded in `docs/planning/0.7.0/printer-profile-sources.md`; equivalence and unavailable resin parameters still need verification.
  - The Orca 2.5.0 CORE One 0.4 mm, Prusament PLA and 0.20 mm SPEED profiles are generated with its native resolver. One overhang estimate matched the official CLI; manufacturer equivalence and the resin profiles remain unverified.
  - A comparison of selected resolved Prusa and Orca settings found matching dimensions and temperatures but different infill patterns; see `docs/core-one-profile-comparison.md`. Complete profile equivalence remains unverified.
  - Orca 2.5.0 Prusa presets are generated through the native resolver, while previously available names removed upstream retain their earlier settings. Other vendor profile updates and manufacturer equivalence remain open.
  - A Photon M7 Max Standard Resin settings constructor uses published dimensions and standard-speed process values and requires caller-supplied density and wait time. It is not a complete manufacturer-verified profile; Phrozen and the remaining values still need verification.
  - The Sonic Mega 8K V2 machine-volume settings are available separately from material settings. The manufacturer download does not identify an Anycubic resin profile; resin parameters and complete profile verification remain open.
- [x] 4.2 Expose auto-orientation, Z rotation and centering in the requested order; test transforms and bounds.
- [x] 4.3 Implement plate arrangement and explicit placement failures; test multiple objects and insufficient volume.
- [ ] 4.4 Validate FDM and SLA support settings, painted regions, islands and collisions; add real-model regressions including Sappho.
  - Prusa SLA estimation and export reject generated supports or pads outside the configured display. Regressions cover both pad states and recovery with a larger display; model-only build-volume validation does not generate supports. The combined Linux check is recorded in `docs/integrated-native-test-0.7.0.md`; macOS validation of this change remains pending.
- [x] 4.5 Compare estimated supports with exported geometry and document known limitations.

## 5. Estimates and previews

- [ ] 5.1 Verify numeric-second time fields and material attribution against upstream results without exporting G-code; document precision and unavailable values.
  - Concrete estimate results preserve typed effective settings and native calculation time for Prusa FDM/SLA, Orca and Dragonfruit. Consumption fields remain at the root; slice result structure is unchanged. Prusa/Orca snapshots cover global settings, so project-specific overrides and transform inputs must be retained separately. The local Linux suite passed 578 tests with 100% Python coverage, and 28 selected tests passed on macOS 27. Installed CI-wheel verification and the comparisons below remain open.
  - Orca 2.5 estimates and model/support material matched official G-code for three single-filament models with supports enabled; totals and times also matched with supports disabled. See `docs/orca-2.5.0-estimate-comparison.md`. The Prusa SLA discrepancy in [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6) and other configurations remain open.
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
  - Regenerated shared C++ output schemas include `ModelPartDiagnostics` and `ModelGeometryDiagnostics`. The geometry regression validates actual Orca binding data and a serialized round trip, including a literal `none` object name. The remaining version/license and platform checks below are still open.
  - OrcaSlicer 2.5.0 is pinned with regenerated settings and rebased patches. Schema generation produced identical Python models on Linux and macOS. STEP, painted supports and model validation have been tested. Six estimates agreed with full G-code exports from the official 2.5.0 release within footer rounding: `docs/orca-2.5.0-estimate-comparison.md`. Further configurations and the full license audit remain open.
  - Linux builds associate bundled shared libraries with installed packages and include their copyright files and common license texts. A locally built Orca wheel and its native archive retained the notices. The audit of static dependencies, macOS and final release artifacts remains open: [issue #8](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/8).
  - macOS builds use delocate to identify external Homebrew libraries and include their formula license files. Locally assembled Prusa, Orca and Dragonfruit stages were checked; an Orca test wheel and native archive retained the XZ and OpenSSL notices. Static dependencies and final release artifacts remain open.
  - The Prusa linker includes heatshrink, LibBGCode and miniz statically; their pinned source license files are now packaged with the Prusa backend. Other static and header-only dependencies still require review.
- [ ] 7.2 Build and test backend-specific artifacts on Linux x86_64 and macOS arm64; document reproducible builds.
  - Release rehearsal [3609](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/3609) passed Linux/macOS installed-wheel tests and separate-job Registry downloads, SHA-256 verification and Twine checks without Nexus publication. A later combined Linux candidate passed 584 installed-wheel tests and an offline Ubuntu check. The latest macOS combined candidate and source/license audit remain open; see `docs/integrated-native-test-0.7.0.md`.
  - macOS retries retain the complete Orca headless patch. Restoring one patched CMake file had left the cached checkout partially patched; the existing reverse check passed after restoring the missing hunk. The CI-only fix does not change artifact keys. The subsequent build and installed-wheel results remain pending.
  - A combined Linux candidate assembled from all four GitLab Registry native archives passed 579 installed-wheel tests with 100% Python coverage and a clean offline Ubuntu smoke check. It includes the separate notice, CORE One and geometry-schema changes; hashes and limits are in `docs/integrated-native-test-0.7.0.md`. The macOS candidate, tag-only release transfer and full audit remain unverified.
  - Pipeline [3579](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/3579) assembled test wheels from the native artifacts and passed 567 tests on Linux (one skipped) and 566 on macOS 27 arm64 (two skipped), with 100% Python coverage on both. These are test wheels, not release artifacts; the tag-only registry transfer remains unverified end to end.
  - macOS CI keeps a separate build directory per native artifact key, avoiding stale source revisions in a reused backend checkout. The new-key builds and release artifacts remain unverified.
  - App-local ICU passed an initial clean Ubuntu test for [issue #7](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/7). A locally assembled macOS 27 wheel passed installation tests, but its license set is incomplete; verify the release artifacts and other supported environments.
  - A later locally assembled macOS 27 arm64 test wheel with Orca 2.5.0 passed 501 tests (two Linux-only tests skipped), with 100% Python coverage. It is not a release artifact or a substitute for the outstanding license audit.
  - The corresponding Linux test wheel passed 503 tests with 100% Python coverage and pyright without errors. Nine selected tests also passed in a clean Ubuntu 24.04 container, covering UVTools, STEP and unsupported Orca GUI formats. The container used the wheel's installed Python environment and test fixtures mounted from the host.
- [x] 7.3 Prototype UVTools Native AOT with C ABI and pybind11; test archive access on Linux and macOS and record package size, startup time and memory.
- [x] 7.4 If Native AOT is infeasible, evaluate in-process hostfxr; document the selected approach and its runtime dependencies.
- [x] 7.5 Implement typed archive metadata, time, layers, previews, diagnostics, conversion and explicit repair for supported formats; test originals remain unchanged and document limitations.

## 8. Runtime and package migration

- [x] 8.1 Benchmark cold and warm timing, CPU, peak RSS and 30 consecutive runs on Linux and macOS; record workloads, errors and recovery behavior.
- [x] 8.2 Document and test supported thread, cancellation and timeout behavior without claiming unsafe native cancellation.
- [x] 8.3 Decide and document compatibility for existing imports, then rename the distribution and package to `pysl1c3r`; test installation, imports and native bindings.
  - Locally assembled Linux and macOS wheels passed the full test suite. Source distributions were installed on both hosts using prebuilt native libraries. Clean release artifacts remain part of task 9.2.
- [x] 8.4 Update documentation and migration examples; verify the existing typed abstractions and FDM/SLA separation remain intact.

## 9. Release integration

- [ ] 9.1 Run integrated real-model and project regressions across supported backends and platforms; record results and unresolved limitations.
  - A local Linux Orca test process crashed when a CORE One soluble estimate followed a multi-plate estimate; see [issue #14](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/14). A patch passed the reproducer with local Linux and macOS bindings; release artifacts remain unverified.
  - Initial Linux wheel and macOS native overlay results: `docs/integrated-native-test-0.7.0.md`; release artifacts and clean-environment testing remain outstanding.
  - A later combined draft checkout passed 533 distinct tests on Linux and 531 on macOS with two skips and 100% cumulative Python coverage after retrying generator tests with `ruff` on PATH. See `docs/integrated-native-test-0.7.0.md`; these are not release artifacts.
  - The local combined Linux wheel also passed four-backend estimation and export, STEP, geometry and UVTools smoke checks in an isolated Ubuntu 24.04 container without system ICU. Other clean systems and release artifacts remain unverified.
  - Locally assembled combined wheels passed 518 tests on Linux and 516 on macOS 27 arm64, with 100% measured Python coverage; two Linux-only tests were skipped on macOS. Release artifacts, clean systems and macOS 26 remain unverified.
- [ ] 9.2 Verify release packages, licenses, migrations and per-platform artifacts before preparing version 0.7.0.

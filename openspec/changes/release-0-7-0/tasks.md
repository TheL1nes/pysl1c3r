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
  - Native configuration validation rejects negative and non-finite purge volumes and multipliers. Previously a negative matrix was accepted and produced a different time and material estimate for a real multi-material project.
  - Bambu- and Orca-compatible 3MF inputs supply their saved colors, purge matrix and multipliers unless explicitly overridden. Conflicting projects require explicit values. The matrix is checked against the selected filament and nozzle counts. Changing project colors or using a multi-color project without a saved matrix requires an explicit matrix; automatic color-based recalculation and other project settings remain unsupported. A real project comparison is recorded in `docs/orca-bbl-2.5.1-profile-comparison.md`.
  - Manual `filament_map` values are checked at the native binding against the resolved filament and nozzle counts before slicing. An incomplete map previously caused incorrect estimates or a process crash when a later filament was used. The same check reports errors during configuration and build-volume validation.
  - Explicit filament profile lists are checked against a supplied diameter list before validation, estimation or slicing. Without this check, an extra diameter can create a slot without a corresponding profile.
  - Filament profiles, per-slot overrides and the purge matrix use typed settings. Object, part, painted-region, layer-range and feature-specific assignments are checked against the available slots; modifier checks use bounding-box overlap rather than exact mesh intersection.
  - A real painted four-filament project was compared to official Orca 2.5 exports after documented settings alignment. Per-slot totals matched footer rounding on both plates; model and tower volumes, flush attribution and two support/interface assignments passed the recorded tolerances. The regressions passed on Linux and macOS 27 arm64. See `docs/orca-2.5.0-estimate-comparison.md` for input changes, settings and tolerances.
  - A separate two-filament overhang with supports assigned to the second slot matched official Orca totals, support and flushing. Other configurations are not covered by these comparisons. The real project's second-plate toolpath and time difference remains open under 5.1 and [issue #11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11).
- [x] 3.2 Implement Orca plate selection and per-plate and per-material results; test multi-plate and single-plate regressions.
- [x] 3.3 Implement Prusa plate selection within actual FDM and SLA capabilities; test supported paths and explicit unsupported errors.
- [x] 3.4 Document material and plate support and verify examples against the public API.

## 4. Profiles, orientation and supports

- [ ] 4.1 Verify manufacturer sources and implement explicit CORE One+, Prusament PLA, Photon Mono M7 Max and Sonic Mega 8K V2 profiles; test values and provenance.
  - `core_one_prusament_pla()` selects Orca's CORE One 0.4 mm and Prusament PLA presets with High Temp Plate, producing 60 °C in the exported start G-code. With complete profiles and no explicit plate, the wrapper now uses Orca's default for the printer and model; previously it selected Cool Plate and produced 35 °C. Explicit bed choices still take precedence. This helper uses Orca presets; full equivalence to Prusa's manufacturer profile is not established.
  - The Prusa CORE One/One+, 0.20 mm SPEED and Prusament PLA profiles are generated through PrusaSlicer 2.9.7's native bundle loader. Linux and macOS generation produced identical files; a Linux estimate matched the official macOS export within G-code rounding. Source hashes and the regression are documented in `docs/core-one-profile-comparison.md`. The unresolved resin and Orca-equivalence requirements below remain open.
  - Orca's CORE One MMU3 0.4 mm, MMU3 0.20 mm SPEED and Prusament PLA presets passed a two-object, two-filament estimate and export regression on Linux and macOS 27. The output includes both tool changes and wipe-tower usage; equivalence to Prusa's CORE One+ profile and physical printer behavior remain unverified.
  - Pinned Prusa and Orca profile sources are recorded in `docs/planning/0.7.0/printer-profile-sources.md`; equivalence and unavailable resin parameters still need verification.
  - The Orca 2.5.0 CORE One 0.4 mm, Prusament PLA and 0.20 mm SPEED profiles are generated with its native resolver. One overhang estimate matched the official CLI; manufacturer equivalence and the resin profiles remain unverified.
  - A comparison of selected resolved Prusa and Orca settings found matching dimensions and temperatures but different infill patterns; see `docs/core-one-profile-comparison.md`. Complete profile equivalence remains unverified.
  - Orca 2.5.1 Prusa presets are generated through the native resolver, while previously available names removed upstream retain their earlier settings. Other vendor profile updates and manufacturer equivalence remain open.
  - Bambu Lab and Elegoo profiles were regenerated against the Orca 2.5.1 source and checked against the native resolver. P2S, multi-material P1P and Elegoo OrangeStorm Giga estimates were compared with official exports; see `docs/orca-bbl-2.5.1-profile-comparison.md` and `docs/orca-elegoo-2.5.1-profile-comparison.md`. Manufacturer equivalence remains open.
  - A Photon M7 Max Standard Resin settings constructor uses published dimensions and standard-speed process values and requires caller-supplied density and waits before and after exposure. Linux and macOS tests confirm that the supplied post-exposure wait affects the estimate. It is not a complete manufacturer-verified profile; Phrozen and the remaining values still need verification.
  - The Sonic Mega 8K V2 machine-volume settings are available separately from material settings. The manufacturer download does not identify an Anycubic resin profile; resin parameters and complete profile verification remain open.
- [x] 4.2 Expose auto-orientation, Z rotation and centering in the requested order; test transforms and bounds.
- [x] 4.3 Implement plate arrangement and explicit placement failures; test multiple objects and insufficient volume.
- [x] 4.4 Validate FDM and SLA support settings, painted regions, islands and collisions; add real-model regressions including Sappho.
  - Combined installed-wheel regressions passed on Linux and macOS 27 arm64 for painted FDM enforcers and blockers, nearby Prusa SLA islands with both support trees, Dragonfruit support collisions, and Prusa supports and pads outside the display. Model-only build-volume validation does not generate supports. The collision regression's stronger triangle-intersection check is in [!221](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/merge_requests/221).
  - The separate Sappho contact regression in [!241](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/merge_requests/241) passed with the current CI Dragonfruit artifact on both platforms: every exported tip centre was within 0.001 mm of the model surface. It checks tip contact, not complete collision freedom or physical printability. Its export-format assumption and the model's self-intersections are documented in that MR and the README.
  - Prusa branching estimates can vary between runs; the independent sampler change in [!218](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/merge_requests/218) remains to be reviewed; [issue #9](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/9) tracks the variability. The support-test MRs are independent of this branch and must also be reviewed.
- [x] 4.5 Compare estimated supports with exported geometry and document known limitations.

## 5. Estimates and previews

- [ ] 5.1 Verify numeric-second time fields and material attribution against upstream results without exporting G-code; document precision and unavailable values.
  - The current Orca 2.5.1 profiles reproduce a 1.498 s Linux/macOS estimate difference on plate 2 of `kuwait-multiplate.3mf`; changing the seam to `back` reduced it to 0.156 s. Configurations, repetition and wipe counts are in `docs/orca-bbl-2.5.1-profile-comparison.md`. The cause and full project-setting equivalence remain unverified.
  - Official Orca 2.5.1 exports on Linux and macOS show the same 638/630 wipe-block counts as the respective bindings for the current-profile comparison; each binding's estimate is within 1.01 s of its platform's official rounded time. The official and binding configurations still differ in some fields.
  - Orca 2.5.1 estimates passed the three-model, support and multi-material comparisons described in `docs/orca-2.5.1-estimate-comparison.md`; the recorded scope and existing limitations still apply.
  - Installed-wheel lifecycle tests verify numeric seconds, typed settings, JSON round trips and estimates without output files for all four engines. The README documents unavailable values and attribution; Prusa and Orca snapshots cover global settings, not per-object project overrides or transform requests.
  - Orca 2.5 estimates were compared with official full exports for three models and a multi-material project; see `docs/orca-2.5.0-estimate-comparison.md`. The second plate still has a documented time and wipe-path difference, tracked in [issue #11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11).
  - The initial Linux PrusaSlicer 2.9.7 estimates were compared with patched full-export references, not a pristine release executable. The `cap.stl` SLA support discrepancy, subsequent sequential-routing comparison and branching variability are documented in `docs/prusa-2.9.7-estimate-comparison.md`, [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6) and [issue #9](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/9).
  - Branching support sampling uses a locally seeded generator instead of the process-wide C random state. Estimate/export regressions passed on Linux and macOS 27; the sampled points change, and cross-platform identity and physical print quality remain unverified.
  - One additional `cap.stl` comparison used the signed PrusaSlicer 2.9.7 macOS release. The candidate's two-thread total matched the release's one-thread total, while two release exports using two threads each reported 0.013834 ml more. Time and exported settings matched. This does not establish a general error bound; see `docs/prusa-2.9.7-estimate-comparison.md`.
  - Dragonfruit has no equivalent upstream support-estimate command. Its unexported box estimates, with and without one support, match independent analytic volume and single-stage timing calculations on Linux and macOS 27; see `docs/dragonfruit-estimate-comparison.md`. These comparisons do not establish physical print accuracy or a general error bound.
- [x] 5.2 Expose embedded thumbnails and generated model PNGs; test their provenance and image output.
- [x] 5.3 Implement supported archive layer range previews; test range boundaries and output images.
- [x] 5.4 Render G-code previews with available move and material distinctions; test representative layers and document the API.

## 6. 3MF normalization

- [x] 6.1 Normalize supported Bambu projects for target slicers, preserving geometry, transforms, assignments and settings where supported; test real projects.
- [x] 6.2 Report unsupported and lost data, preserve the source and document conversion limitations; test round trips and loss reporting.

## 7. Native versions and UVTools

- [ ] 7.1 Verify and pin stable PrusaSlicer, OrcaSlicer and Dragonfruit revisions and licenses; test generated schemas, native patches and STEP support.
  - The inspected macOS Orca artifact contains statically linked libnoise symbols. The pinned libnoise 1.0 source notices and LGPL 2.1 text are included; the reused SDK archive's exact provenance and source/relink arrangements remain unverified.
  - The Python package includes the pybind11 3.1.0 license and the build requirement is pinned to that version. Checked Linux and macOS Prusa/Orca build logs report 3.1.0; UVTools also pins it. Complete artifact provenance remains open.
  - Added package copyright files for Eigen, nlohmann/json and cereal used by the checked Ubuntu 24.04 Prusa build; macOS and other dependency prefixes remain unverified.
  - Added notices for ADMesh, Clipper 6.4.2, NanoSVG and tcb::span to Prusa. The checked Linux binding contains ADMesh, Clipper and NanoSVG symbols; the build also uses the tcb::span header. Source and complete distribution obligations remain open.
  - A Linux Prusa build from a clean checkout of the pinned revision produced installed Prusa and STEP modules byte-identical to the current CI archive. The build reused an existing dependency prefix and system packages; the source and relinking audit remains open. See `docs/integrated-native-test-0.7.0.md`.
  - The Linux Prusa binding also contains symbols from AGG, the GLU tessellator, ankerl::unordered_dense, libnest2d and libigl. Selected notices are included, but exact source provenance, libnest2d relinking and the remaining license audit are not established.
  - The Linux Prusa binding contains QOI encoder and decoder and semver.c symbols. Their licenses are included with its native notices; other static dependencies remain under review.
  - The checked Linux Prusa build includes the bundled Int128 header and contains stb_truetype symbols. Their source notices are included; the remaining static and header-only dependency audit remains open.
  - Native source builds now reject changes beyond the pinned revision and repository patches before and after compilation. A temporary Git index is used without changing the source checkout. Previously checking `HEAD` alone accepted unrelated edits. Prebuilt artifacts and external dependency prefixes are not verified by this check.
  - The Prusa source check accepts the PLY and branching-sampling patches applied by CMake; previously their omission made clean builds fail after compilation. A regression checks both backend patch lists for consistency.
  - Orca's generator also copies the pinned 2.5.1 machine-model manifests and metadata for Prusa, Bambu Lab and Elegoo. The previous manifests retained older model lists even after the machine, process and filament presets were updated. This does not resolve the remaining source and license checks.
  - Restored pinned macOS dependency notices from the separate source audit for Prusa and Orca. The inspected shared-library builds used the same dependency prefix; selected installed headers and OCCT, libjpeg-turbo and Qhull license files were checked against it. Other dependency versions, source obligations and the final release audit remain open.
  - A local Dragonfruit source bundle containing the pinned Rust dependencies was extracted and rebuilt with an empty Cargo home and `--offline --locked`; all 22 Rust library tests passed on Linux. The procedure and limits are in `docs/dragonfruit-source-rebuild.md`. This does not verify release source distribution or the other backends.
  - Linux CI bindings dynamically load bundled GMP, MPFR and NLopt. Substituting different host GMP and MPFR builds in an extracted wheel preserved one Prusa and Orca estimate; macOS 27 bindings contain local symbols from all three. The scope and hashes are in `docs/integrated-native-test-0.7.0.md`; source and relinking arrangements remain open.
  - An unpublished macOS prototype linked both bindings to shared GMP, MPFR and NLopt and passed 20 selected integration cases. Replacing a deliberately modified NLopt changed a direct call without relinking either binding. Its temporary paths and SDK dependencies still require a reproducible build and package; see `docs/integrated-native-test-0.7.0.md`.
  - Local Prusa 2.9.7 and Orca 2.5.1 wheels built from this branch with an external shared-library prefix passed 11 macOS integration checks, including FDM, SLA, STEP and painted supports. Both load their shared math libraries from the package. The automatic dependency build and clean build remain unverified; see `docs/orca-2.5.1-macos-shared-prototype.md`.
  - Regenerated shared C++ output schemas include `ModelPartDiagnostics` and `ModelGeometryDiagnostics`. The geometry regression validates actual Orca binding data and a serialized round trip, including a literal `none` object name. The remaining version/license and platform checks below are still open.
  - OrcaSlicer 2.5.1 produced identical generated schemas on Linux and macOS. STEP, painted supports and model validation passed on the macOS test overlay; estimates were compared with official exports as recorded in `docs/orca-2.5.1-estimate-comparison.md`. The version and license audit remains open.
  - The bundled Orca dependency notices from the 2.5.0 audit are included alongside the 2.5.1 Expat notice. All 1,824 `deps_src` files outside the removed Expat directory and top-level CMake file have identical Git blob IDs across these revisions. This source comparison does not verify which components are linked or complete the release license audit.
  - Linux builds associate bundled shared libraries with installed packages and include their copyright files and common license texts. A locally built Orca wheel and its native archive retained the notices. The audit of static dependencies, macOS and final release artifacts remains open: [issue #8](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/8).
  - macOS builds use delocate to identify external Homebrew libraries and include their formula license files. Locally assembled Prusa, Orca and Dragonfruit stages were checked; an Orca test wheel and native archive retained the XZ and OpenSSL notices. Static dependencies and final release artifacts remain open.
  - Prusa packages notices for heatshrink, LibBGCode, miniz, GLU tessellation, Anti-Grain Geometry, libnest2d, QOI, unordered_dense, ADMesh, semver.c, prusa_fdm_mixer, Clipper, fast_float, tcbspan, and the CGAL and Eigen versions specified in Prusa's dependency build. Platform builds may use different CGAL or Eigen versions. ADMesh refers to an AUTHORS file absent from the bundled source and checked upstream revision; the Debian copyright record is included as supplementary provenance. Other static and header-only dependencies still require review.
  - The unpatched Prusa Linux build includes libigl headers. One included PLY header has a condition concerning sale; its compiled and distribution implications require review. Its notice and the MPL 2.0 text used by most inspected libigl files are included.
  - A Prusa patch restricts the libigl PLY writer to debug builds, where it is called. Release preprocessing no longer includes that header; debug preprocessing still includes it. On Linux, the patched mesh-boolean object compiled and a relinked Prusa binding passed 68 native and geometry tests. Source distribution and other dependency obligations still require review.
- [ ] 7.2 Build and test backend-specific artifacts on Linux x86_64 and macOS arm64; document reproducible builds.
  - A fresh headless Orca Linux source and object build completed offline without downloading `uv`, using existing dependency prefixes and system packages. Relinking those objects using the earlier artifact's RPATH flags reproduced the CI binding byte for byte; four selected integration tests passed with the original installed binding. Clean dependency and macOS builds remain open.
  - A fresh offline Prusa Linux source and object build, using the independently rebuilt three-library prefix and existing system image, reproduced the CI binding after normalizing a duplicate RPATH. Ten targeted integration tests passed; system dependencies and clean builds for the other platforms remain open.
  - Pipeline 3839 passed installed-wheel tests for commit `7296bb4` on Linux x86_64 and macOS 27 arm64. The Prusa modules were incrementally relinked with the current changes and existing dependencies; clean builds and release artifacts remain unverified.
  - A Linux Prusa source rebuild using an existing dependency prefix matched the current CI modules byte for byte and passed six selected FDM, SLA, STEP and profile tests. A later offline rebuild of the three non-system dependencies produced 36 files identical to that prefix; relinking with those files reproduced the raw module byte for byte. System dependencies and the other platforms still require clean-build verification.
  - Pipeline 3669 assembled and tested wheels with Orca 2.5.1 on Linux and macOS 27 arm64; the results and reused artifact hashes are recorded under 9.1. The macOS Orca build reused an existing SDK, so a clean SDK build remains unverified.
  - All four backend archives built in CI for Linux x86_64 and macOS 27 arm64. Combined installed wheels passed 584 Linux tests and 582 macOS tests with two Linux-only skips, 100% Python coverage and zero Pyright errors/warnings. The Mac also passed 22 Rust library tests.
  - The Linux wheel passed an offline Ubuntu check; the Mac wheel passed the runtime smoke check with Homebrew, compiler, SDK directories and network access denied. These are the tested platforms, not verification of Intel or earlier macOS versions.
  - Pipeline 3609 passed separate-job Registry downloads, SHA-256 verification and Twine checks without Nexus publication. Source keys, hashes, build procedures and toolchain limitations are recorded in `docs/integrated-native-test-0.7.0.md`, `docs/macos-validation.md` and the README.
  - Source/relinking/license arrangements remain in 7.1 and 9.2. Those checks covered the previous platform artifacts, not release approval.
- [x] 7.3 Prototype UVTools Native AOT with C ABI and pybind11; test archive access on Linux and macOS and record package size, startup time and memory.
- [x] 7.4 If Native AOT is infeasible, evaluate in-process hostfxr; document the selected approach and its runtime dependencies.
- [x] 7.5 Implement typed archive metadata, time, layers, previews, diagnostics, conversion and explicit repair for supported formats; test originals remain unchanged and document limitations.

## 8. Runtime and package migration

- [x] 8.1 Benchmark cold and warm timing, CPU, peak RSS and 30 consecutive runs on Linux and macOS; record workloads, errors and recovery behavior.
  - A follow-up measured the shared-library macOS builds against the static candidate on one model; see `docs/benchmarks/macos-shared-math.md`. It does not establish a general RAM or speed benefit.
- [x] 8.2 Document and test supported thread, cancellation and timeout behavior without claiming unsafe native cancellation.
- [x] 8.3 Decide and document compatibility for existing imports, then rename the distribution and package to `pysl1c3r`; test installation, imports and native bindings.
  - Locally assembled Linux and macOS wheels passed the full test suite. Source distributions were installed on both hosts using prebuilt native libraries. Clean release artifacts remain part of task 9.2.
- [x] 8.4 Update documentation and migration examples; verify the existing typed abstractions and FDM/SLA separation remain intact.

## 9. Release integration

- [x] 9.1 Run integrated real-model and project regressions across supported backends and platforms; record results and unresolved limitations.
  - Pipeline 3669 tested the upgraded Orca 2.5.1 with the other three backends: 584 passed and one skipped on Linux, 583 passed and two skipped on macOS 27 arm64. Both runs reported 100% Python coverage and no Pyright errors or warnings. Artifact provenance and remaining limitations are recorded in `docs/integrated-native-test-0.7.0.md`.
  - Combined installed wheels passed 584 Linux and 582 macOS 27 arm64 tests, including Sappho, painted supports, nearby SLA islands, support collisions, real multi-plate projects, CORE One profiles and multi-material Orca. The sequential Orca regression for [issue #14](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/14) passed on both hosts.
  - The Linux wheel passed an offline Ubuntu smoke check; the macOS wheel passed the smoke check with network, Homebrew and build directories denied. These are local candidates assembled from CI artifacts and independent draft branches, not published releases. Limitations and source hashes are in `docs/integrated-native-test-0.7.0.md`; release acceptance remains in 9.2.
- [ ] 9.2 Verify release packages, licenses, migrations and per-platform artifacts before preparing version 0.7.0.

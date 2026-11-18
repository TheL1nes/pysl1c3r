# Tasks

## 1. 3MF inspection

- [x] 1.1 Add typed project, plate, object and transform models; verify against Bambu and Prusa 3MF fixtures.
- [x] 1.2 Expose materials, colors, printer metadata, thumbnails and saved estimates; test absent and conflicting metadata.
- [x] 1.3 Reject malformed and unsafe archives and test bounded resource use; document inspection and its limitations.

## 2. Model validation and repair

- [ ] 2.1 Implement typed geometry findings and skipped-check reporting; test damaged and valid meshes without slicing.
- [x] 2.2 Validate models against FDM and SLA configurations; test dimensions and incompatible settings.
- [x] 2.3 Implement opt-in repair to a separate file with a change report; test preservation of the original and document supported repairs.

## 3. Materials and plates

- [ ] 3.1 Implement typed Orca material slots, assignments and purge settings; verify a multi-material project against upstream.
  - An official Orca 2.5 comparison of the painted multi-plate fixture remains inconclusive: the original project is rejected by the CLI, and a modified copy produced different effective settings. See `docs/orca-2.5.0-estimate-comparison.md`.
- [x] 3.2 Implement Orca plate selection and per-plate and per-material results; test multi-plate and single-plate regressions.
- [x] 3.3 Implement Prusa plate selection within actual FDM and SLA capabilities; test supported paths and explicit unsupported errors.
- [x] 3.4 Document material and plate support and verify examples against the public API.

## 4. Profiles, orientation and supports

- [ ] 4.1 Verify manufacturer sources and implement explicit CORE One+, Prusament PLA, Photon Mono M7 Max and Sonic Mega 8K V2 profiles; test values and provenance.
  - Pinned Prusa and Orca profile sources are recorded in `docs/planning/0.7.0/printer-profile-sources.md`; equivalence and unavailable resin parameters still need verification.
- [x] 4.2 Expose auto-orientation, Z rotation and centering in the requested order; test transforms and bounds.
- [x] 4.3 Implement plate arrangement and explicit placement failures; test multiple objects and insufficient volume.
- [ ] 4.4 Validate FDM and SLA support settings, painted regions, islands and collisions; add real-model regressions including Sappho.
- [x] 4.5 Compare estimated supports with exported geometry and document known limitations.

## 5. Estimates and previews

- [ ] 5.1 Verify numeric-second time fields and material attribution against upstream results without exporting G-code; document precision and unavailable values.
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
  - Inspection of the local macOS Prusa candidate found no object files or static archives in its wheel and no GMP, MPFR or NLopt C/header sources in its sdist. The sdist contains the build script and core patches; the build's separate dependency-download cache contains 22 files (426 MiB). Source and relinking arrangements for release remain unverified.
  - An unpublished 773 MiB prototype collects the patched Prusa and Orca source trees, project sdist and dependency downloads used in the local macOS builds. It has not been tested as an offline rebuild and omits object files and other backend/toolchain sources; see `docs/macos-native-source-audit.md`.
  - A local experiment relinked both macOS bindings from existing build trees using copies of GMP, GMPXX, MPFR and an NLopt archive containing a test symbol; the symbol was present and 78 native and geometry tests passed. The source prototype lacks the required objects and procedure, so offline relinking and distribution arrangements remain unverified.
  - A second, unpublished relink-input archive was extracted elsewhere and linked both bindings with network and original build directories denied; 78 overlay tests passed on the same Mac. A separate probe linked a deliberately modified NLopt and confirmed its changed optimizer result in both bindings. It still depends on the host SDK and toolchain and was not tested as a complete wheel. Distribution arrangements remain open.
  - Added c-blosc, bundled Zstandard 1.4.1 and Z3 4.15.1 notices for the inspected macOS Prusa build. All 82 vendored Zstandard files matched their upstream v1.4.1 counterparts by checksum. Remaining dependencies and source obligations still require review.
  - Added the pinned NLopt 2.5.0 top-level and algorithm notices to Prusa and Orca artifacts, including the Luksan notice. The tested macOS builds link NLopt statically; its excluded routines, source and relinking arrangements still require review.
  - The NLopt README says three of the four excluded Luksan routines were not converted; source-name and archive-symbol searches found none of the four names in the inspected macOS build. This does not exclude copied or renamed code; see `docs/nlopt-macos-audit.md`.
  - Added the pinned GMP 6.2.1 and MPFR 4.2.1 license and README files to Prusa and Orca artifacts. The tested macOS builds link these libraries statically; source and relinking arrangements must still be reviewed before release.
  - Added notices for the Expat, libpng, Qhull and libjpeg-turbo versions selected by the pinned macOS dependency recipe, including IJG attribution and Qhull source location. Other versions and static dependencies still require review.
  - Prusa and Orca macOS artifacts also include the pinned Boost 1.83.0 license and oneTBB 2021.5.0 license and third-party notices. Local backend wheels and native archives retained the source-matched files. Individual Boost copyright notices and other static dependencies remain under review.
  - Prusa and Orca macOS artifacts now include notices for OCCT 7.6.1 and the pinned Prusa OpenVDB fork; local backend wheels and native archives retained the source-matched files. Custom dependency versions, other static libraries and source obligations still require review.
  - OrcaSlicer 2.5.0 is pinned with regenerated settings and rebased patches. Schema generation produced identical Python models on Linux and macOS. STEP, painted supports and model validation have been tested. Six estimates agreed with full G-code exports from the official 2.5.0 release within footer rounding: `docs/orca-2.5.0-estimate-comparison.md`. Further configurations and the full license audit remain open.
  - Dragonfruit builds collect license files and Cargo manifests for the target dependency graph. A fresh Linux x86_64 native build and locally assembled wheel and native archive retained all 126 external entries; macOS CMake installation retained 130. Four version-specific fallbacks cover crates that omit their license files. Verify final release artifacts and remaining source obligations.
  - Linux builds associate bundled shared libraries with installed packages and include their copyright files and common license texts. A locally built Orca wheel and its native archive retained the notices. The audit of static dependencies, macOS and final release artifacts remains open: [issue #8](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/8).
  - The inspected Orca Linux link also includes libnest2d, miniz and zlib statically. Additional notices for these and selected bundled headers are included; other static dependencies, corresponding-source obligations and final artifacts remain under review.
  - macOS builds use delocate to identify external Homebrew libraries and include their formula license files. Locally assembled Prusa, Orca and Dragonfruit stages were checked; an Orca test wheel and native archive retained the XZ and OpenSSL notices. Static dependencies and final release artifacts remain open.
  - The Prusa linker includes heatshrink, LibBGCode and miniz statically; their pinned source license files are now packaged with the Prusa backend. Other static and header-only dependencies still require review.
- [ ] 7.2 Build and test backend-specific artifacts on Linux x86_64 and macOS arm64; document reproducible builds.
  - Against that installed wheel on macOS 27, a combined unit, integration and schema-generator run passed 603 tests with five Linux-only skips and 100% measured Python coverage (8,167 statements; abstract methods excluded). Updated Homebrew and external notice tests passed separately. macOS 26 execution remains unverified.
  - A later locally assembled wheel combined all four backend artifacts targeting macOS 26; its 24 Mach-O files declared minimums no higher than 26.0. On macOS 27 it passed four-slicer estimates, the full integration directory (263 tests, five Linux-only skips) and the unit directory (333 tests); the new external notice test passed separately. An earlier selected run missed a test helper, which was supplied before the full integration run. These runs did not measure coverage. macOS 26 runtime, the complete license audit and release artifacts remain unverified.
  - A Dragonfruit-only native artifact targeting macOS 26 was built on macOS 27 and its binding passed selected tests on that host. The other backends and execution on macOS 26 remain unverified.
  - Experimental XZ and OpenSSL libraries targeting macOS 26 passed a mixed-package smoke test on macOS 27. A second OpenSSL build matched the inspected Homebrew symbol names and passed 73 native integration tests, but embeds temporary paths. Neither library has been verified on macOS 26 or included in release artifacts.
  - An experimental UVTools native artifact with a macOS 26 Emgu CV build passed selected archive tests on macOS 27. A full-wheel check still rejected the macOS 27 Prusa and Orca bindings; source, license and macOS 26 execution verification remain open.
  - App-local ICU passed an initial clean Ubuntu test for [issue #7](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/7). A locally assembled macOS 27 wheel passed installation tests, but its license set is incomplete; verify the release artifacts and other supported environments.
  - Prebuilt macOS wheel assembly now checks architecture and deployment target with delocate and keys native artifacts by target. A 27.0-based test stage was rejected for target 26.0; a 27.0 wheel passed a smoke test. A native 26.0 build and test remain open.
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
  - Initial Linux wheel and macOS native overlay results: `docs/integrated-native-test-0.7.0.md`; release artifacts and clean-environment testing remain outstanding.
  - Locally assembled combined wheels passed 518 tests on Linux and 516 on macOS 27 arm64, with 100% measured Python coverage; two Linux-only tests were skipped on macOS. Release artifacts, clean systems and macOS 26 remain unverified.
- [ ] 9.2 Verify release packages, licenses, migrations and per-platform artifacts before preparing version 0.7.0.

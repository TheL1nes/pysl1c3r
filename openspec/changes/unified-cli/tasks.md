# Tasks

## 1. Executable and configuration

- [x] 1.1 Add Typer and the `pysl1c3r` console entry point; verify installed `pysl1c3r --help` and `uv tool run pysl1c3r --help`.
- [x] 1.2 Accept structured settings through the exact existing Pydantic models; test defaults, constraints, nested values, errors and schema discovery against the Python API.

- [x] 1.3 Add `Slicer` and automatic backend selection from an explicit printer or a 3MF printer, project requirements and compatible typed common settings. Preserve project settings unless explicitly overridden; report conflicts and unknown profiles.
- [x] 1.4 Expose the existing backend-specific Pydantic settings as explicit CLI options.

## 2. Slicer operations

- [x] 2.1 Expose Prusa FDM and SLA operations through the common interface; test supported operations, settings and failures with existing fixtures and document examples.
- [x] 2.2 Expose Orca operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [x] 2.3 Expose Dragonfruit operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [x] 2.4 Expose backend-specific capabilities without inventing unsupported ones; test discoverability and unsupported-operation errors for each backend.

- [x] 2.5 Expose G-code and SLA layer previews, embedded 3MF preview read/write and estimates, 3MF normalization and material painting, and supported project creation and export.
- [x] 2.6 Generate model thumbnails using the material colors and paint from 3MF projects.
- [ ] 2.7 Rebuild the Orca native binding from the current source and run the material-color preview integration tests against the rebuilt binding, covering painted and assigned colors in PrusaSlicer and OrcaSlicer 3MF projects.
  - The Linux run against the older binding passed five preview tests and failed four color-rendering tests because the binding lacks the material-color arguments. Verify the rebuilt binding before treating this check as complete.

## 3. Output and integration

- [x] 3.1 Serialize results with the existing result models, report output paths and return clear nonzero errors; test JSON output and failures.
- [x] 3.2 Document installation, help and settings with runnable `uv tool run pysl1c3r` examples for each backend and its common operations; execute the documented examples.
  - All 53 README commands passed using an isolated macOS Python 3.13 wheel and suitable input fixtures.
  - All 19 additional backend-specific examples passed on macOS with `uv tool run` using the local Python 3.13 wheel and a small STL fixture.
  - Compared the installed CLI command tree with the README examples; every `tool` command and every operation registered for each `slicer` backend has an example.
  - The standalone Python example for automatic selection from a 3MF and an explicit layer-height override ran on macOS against a Prusa project fixture.
- [x] 3.3 Run repository lint, type and coverage checks and installed-wheel integration tests across supported platforms; record results.
  - Pyright verified the installed macOS Python 3.13 wheel with 100% type completeness for all 6,532 exported symbols (`--ignoreexternal`).
  - Linux x86_64, Python 3.13: a clean installed-wheel run passed 737 tests and skipped six macOS-only cases; the material-preview integration module was excluded because this wheel uses the older Orca binding. The updated binding was tested separately as recorded below.
  - After adding the backend updater, the macOS ARM64 Python 3.13 installed-wheel suite passed 741 tests with 100% line coverage, seven Linux-specific skips, and no Pyright warnings. The installed wheel's 202 Python modules matched the current package source byte-for-byte.
  - macOS ARM64, Python 3.13: the CI test script ran the installed wheel with 724 tests passed, 100% line coverage (8,352 statements) and seven Linux-only skips; Pyright reported no warnings. Pyright also reported 100% package type completeness with `--ignoreexternal`. The wheel reused existing native libraries.
  - All 202 Python modules in that wheel were compared byte-for-byte with the current source checkout and matched.
  - macOS, Python 3.13: isolated `uv tool run` exercised automatic estimation, 3MF inspection, geometry validation, invalid metadata handling, and painted Prusa and Orca thumbnails. Real Prusa and Orca projects were sliced with explicit profiles while retaining their saved settings. Projects created with an explicit printer retained it for subsequent automatic selection.
  - Linux x86_64, Python 3.13: an installed wheel with the newly built Orca binding and 1.0.2 Prusa and Dragonfruit libraries passed 19 material-preview and saved-estimate tests, 144 CLI and preview tests, and all 22 current preview tests. A later Python 3.13 run passed 147 tests with a 1.0.2 Orca binding, but four material-color preview tests failed because that binding predates the new API; the updated binding was verified in the earlier installed-wheel run. Python 3.12 and 3.14 each passed 43 CLI/backend tests with 1.0.2 native libraries.
  - A subsequent full Linux run was interrupted: the only retained native Orca library exposed the old six-argument preview API, and the per-user `/tmp` quota prevented test fixtures from being written. It is not evidence that the full suite passes on Linux.
  - With temporary files on disk, 162 Linux CLI and backend-updater tests passed against the current Python source and retained native libraries. The Orca library used in this run does not support the new material-color preview API.
  - The same 162 tests also passed with an installed Linux Python 3.13 wheel, assembled without recompilation from those retained native libraries. The tested import came from the isolated environment's `site-packages`; the Orca preview limitation still applies.
  - A broader installed-wheel Linux run collected 743 tests with the material-preview integration module excluded: 730 passed, six macOS-only cases were skipped, and seven failed due to missing TBB headers, Ruff, or Orca notices in the manually assembled native stage. All seven passed when rerun after fixing those test-environment inputs; this was not a single clean full-suite run.
  - All 202 installed Linux Python modules matched the current package source byte-for-byte; the retained native Orca library still predates material-color previews.
  - macOS, Python 3.12–3.14: independently built wheels passed 151 CLI and material-preview tests per version; isolated `uv tool run` also exposed all backends. These wheels reuse existing native libraries, including the updated Orca binding.
  - The installed console executable was exercised on macOS with Python 3.12–3.14, on Linux with Python 3.13, and under Wine with Python 3.12. The Wine wheel reused 1.0.2 native libraries.
  - Windows x86_64 under Wine: 144 CLI tests passed on an installed Python 3.12 wheel with 1.0.2 native libraries; the thumbnail test requires the updated Orca binding. Earlier, 112 CLI tests passed per Python 3.12–3.14 with 1.0.2 native libraries, and an installed Python 3.12 Orca wheel with the updated binding passed 119 CLI and material-preview tests.
  - Ruff and Import Linter passed. Pyright reported no errors; the unbuilt Linux checkout has 15 missing-native-source warnings.
  - A Bambu Studio project selected Orca automatically, but its saved `raft_first_layer_expansion=-1` failed Orca's configuration validation and was preserved.

## 4. Backend updates

- [ ] 4.1 Use the existing three-day GitLab Renovate schedule to propose updates to the stable upstream releases of PrusaSlicer, OrcaSlicer and Dragonfruit.
  - Local Renovate configuration uses the existing schedule and GitHub's latest stable release endpoint. A local dry run detected separate branches for Prusa, Orca and, using an older test pin, Dragonfruit; no MR was created or schedule deployed.
  - The scheduler's local configuration allows only the three fixed update commands. The backend updater checks that the current project version is published before preparing a patch; it cannot release the unpublished 1.1.0 during this work.
  - A live PyPI lookup for the current 1.1.0 version returned HTTP 404, so the updater's published-version gate stops before changing files or preparing a release.
  - The prepared scheduler configuration permits long native updates without Renovate's default 15-minute command timeout and emits a heartbeat while Renovate captures command output. The existing macOS runner reports no maximum timeout; the scheduled job has not been run with this configuration.
  - The pinned revisions match upstream release tags `version_2.9.7`, `v2.5.3`, and `v0.2.3`, respectively. New stable Prusa and Orca releases are available; Dragonfruit is current.
- [ ] 4.2 Update the actual native sources, pinned revisions and integrity hashes together; preserve the Dragonfruit adaptations and regenerate affected schemas and profiles. Report conflicts instead of silently publishing an incomplete update.
  - Prusa and Orca revision and checksum plans were verified against the pinned sources and the newer 2.9.8 and 2.5.4 releases. They reject failed downloads and concurrent changes without modifying the checkout.
  - Dragonfruit preparation verifies the parent and plugin revisions and plans three-way merges without writing. Conflicts, divergent history, and changes to extracted I/O require review; the 0.3.3 preview exercised these rejection paths. Schema/profile regeneration, integration and a full build remain outstanding.
  - `python -m scripts.prepare_backend_update <backend>` applies one verified plan in a clean checkout, returns that release as JSON and rejects concurrent file or HEAD changes. It does not regenerate schemas or create a merge request; 33 backend-update unit tests pass, including the complete release-to-revision-and-hashes flow for both C++ backends.
  - The command was also run in a clean temporary checkout against the live Dragonfruit release; its JSON identified `v0.2.3` as current without modifying tracked files.
  - The ten preparation tests, including a concurrent commit and both full C++ release preparation paths, also passed in the isolated macOS CI test environment; its Pyright check reported no warnings.
  - On macOS, the preparation command updated temporary clean checkouts against the actual newer Prusa and Orca releases; each changed only the corresponding revision and `CMakeLists.txt` hashes. The live Dragonfruit stable release matched its pinned revision.
  - The existing Orca schema generator ran against the pinned source and an existing macOS native build; its generated input matched the checked-in model. An updated-source build and profile regeneration still need integration.
  - A clean upstream checkout confirmed that all current Prusa patches apply to 2.9.8. Orca 2.5.4 rejects `orca.patch` in `src/libslic3r/GCode/GCodeProcessor.cpp`; an update must surface that conflict and must not merge automatically until it is fixed and tested.
  - `python -m scripts.refresh_backend <backend>` prepares the update, builds the selected backend and invokes its existing schema generator; Orca also runs its profile updater. It aborts on changed Prusa profiles or failed builds. Its current-release path was exercised against the live Dragonfruit release; successful Orca and Dragonfruit updates still require end-to-end verification.
  - On macOS, the Renovate command updated Prusa 2.9.7 to 2.9.8, built it, regenerated its schema and increased a test project from 1.0.2 to 1.0.3. The schema did not change. Orca 2.5.4 failed on the existing incompatible patch before recording successful regeneration or bumping the test version.
  - The quality gate accepted the completed Prusa update and rejected the incomplete Orca update. Forty-nine backend-updater unit tests, Ruff and Pyright passed; the Linux source checkout has 15 pre-existing warnings for absent native modules.
  - Orca profile-tool configuration succeeded with the pinned source on macOS. Its updater imports the published project version, and its CMake configuration needs pybind11; both dependencies are included in the prepared update path. A successful end-to-end update remains untested because the current upstream patch does not apply.
  - The profile resolver reused an existing Orca build on macOS: Ninja compiled and linked only the resolver in two steps, and the updater successfully processed a temporary copy of 1,840 profile JSON files.
  - All 49 backend-updater unit tests passed on macOS after the resolver build was changed to reuse the existing native build.
- [ ] 4.3 Rebuild and test updated backends before merging, publish a patch release after a successful merge, and verify that repeated runs do not create duplicate merge requests. Do not publish 1.1.0 as part of this work.
  - Backend update MRs named `renovate/backend-prusa`, `renovate/backend-orca`, or `renovate/backend-dragonfruit` require Windows native builds and Wine tests in addition to the existing Linux and macOS checks. A quality gate rejects updates without completed regeneration or with an incorrect upstream revision. Local CI configurations pass GitLab's lint; neither configuration has been deployed or tested in a live MR pipeline.

# Tasks

## 1. Executable and configuration

- [ ] 1.1 Add Typer and the `pysl1c3r` console entry point; verify installed `pysl1c3r --help` and `uv tool run pysl1c3r --help`.
- [ ] 1.2 Accept structured settings through the exact existing Pydantic models; test defaults, constraints, nested values, errors and schema discovery against the Python API.

## 2. Slicer operations

- [ ] 2.1 Expose Prusa FDM and SLA operations through the common interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.2 Expose Orca operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.3 Expose Dragonfruit operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.4 Expose backend-specific capabilities without inventing unsupported ones; test discoverability and unsupported-operation errors for each backend.

## 3. Output and integration

- [ ] 3.1 Serialize results with the existing result models, report output paths and return clear nonzero errors; test JSON output and failures.
- [ ] 3.2 Document installation, help, settings and runnable examples for each backend; execute the documented examples.
- [ ] 3.3 Run repository lint, type and coverage checks and installed-wheel integration tests across supported platforms; record results.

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

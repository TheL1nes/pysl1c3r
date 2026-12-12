# Tasks

## 1. Windows build environment

- [x] 1.1 Configure a Linux GitLab job with Wine, Windows Python 3.12 and Windows-targeting C++ and Rust toolchains; verify their versions in CI.
- [x] 1.2 Prepare pinned Windows dependencies for Prusa, Orca and STEP; build them for Windows on the Linux runner and document the reproducible commands.

## 2. Native backends and package

- [ ] 2.1 Build the Dragonfruit binding for Windows and verify import and estimate in a test wheel installed under Wine.
- [ ] 2.2 Build and package Prusa FDM and SLA bindings for Windows, including STEP dependencies; test import, estimate, slice, export and STEP input from an installed wheel.
- [ ] 2.3 Build and package the Orca binding for Windows; test import, estimate, slice, export and STEP input from an installed wheel.
- [ ] 2.4 Verify all backends in one Python process, Unicode paths, and recovery after errors under Wine; fix any confirmed DLL loading or runtime issues.

## 3. Distribution and CI

- [ ] 3.1 Extend the existing platform-specific native artifact cache and GitLab jobs for Windows; verify an unchanged backend reuses its artifact.
- [ ] 3.2 Build a complete Windows wheel, inspect its transitive native dependencies, and run the relevant existing test suite against the installed wheel under Wine on the Linux runner.
- [ ] 3.3 Add Windows to release publication only after its required checks pass; verify installation and representative engine operations from the actual published artifact and record its hash, Wine version and host details.
- [ ] 3.4 Document the Wine-tested environment, installation and build prerequisites without claiming native Windows testing; verify the documented commands under Wine.

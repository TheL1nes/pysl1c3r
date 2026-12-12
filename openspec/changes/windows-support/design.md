# Design

## Context

The existing build script supports Linux and macOS, the CMake installation and artifact utilities assume Unix shared library names, and GitLab has only Linux and macOS runners available. The existing public wrappers and upstream slicer sources remain the integration boundary.

## Goals / Non-Goals

**Goals:** Reuse the current backends, Pydantic contracts and native artifact workflow; build for Windows x86-64 with Python 3.12 and preserve STEP support.

**Non-Goals:** A separate package, CLI-based backend, UVTools dependency, Windows ARM64 support or a comparison of native slicer results across operating systems.

## Decisions

- Build Windows-targeted native libraries with the existing CMake projects and a compatible C++ and Rust toolchain on Linux. Use Wine with Windows Python to execute the resulting wheel.
- Package the Windows extension modules and dependent DLLs in the existing wheel. Resolve DLL loading through a Windows-supported mechanism while preserving the package's current Python interface. Inspect transitive dependencies rather than assuming a successful build yields a self-contained wheel.
- Extend the existing backend-specific artifact caching and GitLab release pipeline for Windows. Avoid compiling the slicers on every ordinary commit when matching native artifacts already exist.
- Run integration tests against the installed wheel with Windows Python under Wine, including all engines, STEP, Unicode paths, estimation and output export. Preserve the existing Linux and macOS checks.

## Risks / Trade-offs

- [Wine is not Windows] → Record Wine and host versions, describe the tested environment accurately, and do not claim native Windows testing.
- [Prusa and Orca use overlapping native libraries] → Test each backend and mixed use in one Python process, including DLL loading and STEP imports.
- [Dependency tooling may differ from the Unix build] → Document pinned Windows build prerequisites and verify them in the Linux runner before release.

# Proposal

## Why

The package currently publishes tested Linux and macOS wheels but cannot be built or installed natively on Windows. Windows users need the same Python wrapper without relying on Linux emulation or slicer executables.

This change targets the 1.0.0rc3 release.

## What Changes

- Build and package all three native backends for Windows x86-64 and Python 3.12.
- Build Windows artifacts and test the installed wheel under Wine on a Linux GitLab runner, reusing existing native artifact caching.
- Document Windows installation requirements and clearly identify Wine as the tested environment.
- Preserve the existing Python API, slicer behavior and Linux/macOS support.

## Capabilities

### New Capabilities

- `windows-native-package`: Native Windows build, distribution and verification of the existing Python package.

### Modified Capabilities

None.

## Impact

CMake, native bindings and runtime loading, build and dependency scripts, native artifact packaging, GitLab CI, integration tests and installation documentation. The public Python API is unchanged. A Windows-targeting toolchain and Wine are required on the Linux runner.

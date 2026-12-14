# Windows dependencies

Build the Windows x86-64 dependencies on Linux with the MinGW-w64 POSIX
compiler. On Ubuntu 24.04 the required tools are `git`, `patch`, `cmake`,
`ninja-build`, `build-essential`, `autoconf`, `automake`, `libtool`, `m4`, `perl`,
`texinfo`, `python3`, and `g++-mingw-w64-x86-64-posix`. The Wine tests also
require `wine` and `wine64`.

The dependency builder uses a fresh directory and one compiler process by
default because OpenVDB needs substantial memory. Run it from the repository
root and choose the backend:

```bash
SLICER_ENGINE_WINDOWS_DEPS_DIRECTORY="$PWD/build/windows-prusa" \
    bash scripts/windows/build_dependencies.sh prusa
SLICER_ENGINE_WINDOWS_DEPS_DIRECTORY="$PWD/build/windows-orca" \
    bash scripts/windows/build_dependencies.sh orca
```

To build a backend wheel in a Python environment containing `build`,
`scikit-build-core` and `pybind11`, run:

```bash
bash scripts/windows/build_native.sh prusa  # or orca or dragonfruit
```

The Dragonfruit build also requires the Rust `x86_64-pc-windows-gnu` target.
The manual `native-build-windows` jobs use the GitLab package registry to reuse
the unchanged backend's artifact.

The two prefixes are kept separate because the backends use different pinned
versions of some dependencies, including Open CASCADE. The Orca prefix starts
with a copy of the Prusa prerequisites and then builds Orca's own dependencies.
The dependency builder does not produce a Windows wheel.

The manual `windows-toolchain` GitLab job builds a Dragonfruit-only test wheel
and verifies its binding and an estimate with Windows Python under Wine. This
partial wheel is not a distributable package.

`scripts/windows/test_prusa.py` checks the Prusa binding from an installed
Prusa-only test wheel under Wine, including FDM and SLA estimates and slicing,
3MF export, and STEP input. This partial wheel is not a distributable package.

`scripts/windows/test_mixed.py` checks all three bindings in one Windows Python
process, including Unicode input paths, error recovery, and the operations in
the individual backend tests. Run it with Prusa and Orca imported first in
separate processes. Set `LC_ALL=C.UTF-8` when running Wine on Linux.

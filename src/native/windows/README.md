# Windows dependencies

Build the Windows x86-64 dependencies on Linux with the MinGW-w64 POSIX
compiler. On Ubuntu 24.04 the required tools are `git`, `patch`, `cmake`,
`ninja-build`, `build-essential`, `autoconf`, `automake`, `libtool`, `m4`, `perl`,
`texinfo`, `python3`, and `g++-mingw-w64-x86-64-posix`. The Wine tests also
require `wine` and `wine64`.

The following commands use fresh source and build directories. Run them from
the repository root in Bash; builds are deliberately limited to one compiler
process because OpenVDB needs substantial memory.

```bash
export LC_ALL=C.UTF-8
export CMAKE_BUILD_PARALLEL_LEVEL=1
export SLICER_ENGINE_DEPENDENCY_PARALLEL_LEVEL=1
root="$PWD"
build="$root/build/windows-dependencies"
prusa_source="$build/prusa-source"
orca_source="$build/orca-source"
prusa_prefix="$build/prusa"
orca_prefix="$build/orca"
mkdir -p "$build"

git init "$prusa_source"
git -C "$prusa_source" remote add origin https://github.com/prusa3d/PrusaSlicer.git
git -C "$prusa_source" fetch --depth 1 origin "$(cat src/native/core/prusa-revision.txt)"
git -C "$prusa_source" checkout --detach FETCH_HEAD
cp src/native/windows/boost-log-winsock.patch "$prusa_source/deps/+Boost/"
git -C "$prusa_source" apply "$root/src/native/windows/dependencies.patch"

selection=()
for dependency in Boost CGAL Cereal CURL Eigen EXPAT GLEW GMP JPEG MPFR NLopt OCCT OpenVDB PNG Qhull TBB Blosc OpenEXR json z3 LibBGCode heatshrink NanoSVG ZLIB; do
    selection+=("-DPrusaSlicer_deps_SELECT_${dependency}=ON")
done
cmake -S "$prusa_source/deps" -B "$build/prusa-build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$root/src/native/windows/toolchain.cmake" \
    -DCMAKE_INSTALL_PREFIX="$prusa_prefix" \
    -DPrusaSlicer_deps_DEP_INSTALL_PREFIX="$prusa_prefix" \
    -DPrusaSlicer_deps_SELECT_ALL=OFF -DBUILD_SHARED_LIBS=ON \
    -DDEP_MAX_THREADS=1 "${selection[@]}"
cmake --build "$build/prusa-build" --parallel 1

git init "$orca_source"
git -C "$orca_source" remote add origin https://github.com/SoftFever/OrcaSlicer.git
git -C "$orca_source" fetch --depth 1 origin "$(cat src/native/core/orca-revision.txt)"
git -C "$orca_source" checkout --detach FETCH_HEAD
cp src/native/windows/windows-dll-prefix.cmake "$orca_source/deps/OCCT/"
git -C "$orca_source" apply "$root/src/native/windows/orca-dependencies.patch"
mkdir -p "$orca_prefix"
cp -a "$prusa_prefix/." "$orca_prefix/"
cmake -S src/native/deps -B "$build/orca-build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$root/src/native/windows/toolchain.cmake" \
    -DCMAKE_INSTALL_PREFIX="$orca_prefix" \
    -DSLICER_ENGINE_PRUSA_SOURCE="$prusa_source" \
    -DSLICER_ENGINE_ORCA_SOURCE="$orca_source" \
    -DSLICER_ENGINE_DEPS_PREFIX="$orca_prefix"
cmake --build "$build/orca-build" --parallel 1 --target \
    dep_Eigen dep_Draco dep_CGAL dep_EXPAT dep_Assimp dep_OpenCV dep_OCCT dep_libnoise dep_GLFW dep_OpenSSL
```

The two prefixes are kept separate because the backends use different pinned
versions of some dependencies, including Open CASCADE. The Orca prefix starts
with a copy of the Prusa prerequisites and then builds Orca's own dependencies.
These commands build dependencies only; they do not produce a Windows wheel.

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

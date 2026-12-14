#!/usr/bin/env bash
set -euo pipefail

backend="${1:?expected prusa or orca}"
if [[ "$backend" != prusa && "$backend" != orca ]]; then
    echo "Expected prusa or orca" >&2
    exit 2
fi

export LC_ALL=C.UTF-8
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
export SLICER_ENGINE_DEPENDENCY_PARALLEL_LEVEL="${SLICER_ENGINE_DEPENDENCY_PARALLEL_LEVEL:-1}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
build="${SLICER_ENGINE_WINDOWS_DEPS_DIRECTORY:-$root/build/windows-dependencies}"
prusa_source="$build/prusa-source"
orca_source="$build/orca-source"
prusa_prefix="$build/prusa"
orca_prefix="$build/orca"
mkdir -p "$build"

git init "$prusa_source"
git -C "$prusa_source" remote add origin https://github.com/prusa3d/PrusaSlicer.git
git -C "$prusa_source" fetch --depth 1 origin "$(cat "$root/src/native/core/prusa-revision.txt")"
git -C "$prusa_source" checkout --detach FETCH_HEAD
cp "$root/src/native/windows/boost-log-winsock.patch" "$prusa_source/deps/+Boost/"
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
    -DDEP_MAX_THREADS="$SLICER_ENGINE_DEPENDENCY_PARALLEL_LEVEL" "${selection[@]}"
cmake --build "$build/prusa-build" --parallel "$CMAKE_BUILD_PARALLEL_LEVEL"

prefix="$prusa_prefix"
if [[ "$backend" == orca ]]; then
    git init "$orca_source"
    git -C "$orca_source" remote add origin https://github.com/SoftFever/OrcaSlicer.git
    git -C "$orca_source" fetch --depth 1 origin "$(cat "$root/src/native/core/orca-revision.txt")"
    git -C "$orca_source" checkout --detach FETCH_HEAD
    cp "$root/src/native/windows/windows-dll-prefix.cmake" "$orca_source/deps/OCCT/"
    git -C "$orca_source" apply "$root/src/native/windows/orca-dependencies.patch"
    mkdir -p "$orca_prefix"
    cp -a "$prusa_prefix/." "$orca_prefix/"
    cmake -S "$root/src/native/deps" -B "$build/orca-build" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_TOOLCHAIN_FILE="$root/src/native/windows/toolchain.cmake" \
        -DCMAKE_INSTALL_PREFIX="$orca_prefix" \
        -DSLICER_ENGINE_PRUSA_SOURCE="$prusa_source" \
        -DSLICER_ENGINE_ORCA_SOURCE="$orca_source" \
        -DSLICER_ENGINE_DEPS_PREFIX="$orca_prefix"
    cmake --build "$build/orca-build" --parallel "$CMAKE_BUILD_PARALLEL_LEVEL" --target \
        dep_Eigen dep_Draco dep_CGAL dep_EXPAT dep_Assimp dep_OpenCV dep_OCCT dep_libnoise dep_GLFW dep_OpenSSL
    prefix="$orca_prefix"
fi

curl -fsSL --retry 3 https://github.com/qhull/qhull/archive/refs/tags/v8.1-alpha3.zip -o "$build/qhull.zip"
echo "7bd9b5ffae01e69c2ead52f9a9b688af6c65f9a1da05da0a170fa20d81404c06  $build/qhull.zip" | sha256sum -c -
unzip -q "$build/qhull.zip" -d "$build"
cmake -S "$build/qhull-8.1-alpha3" -B "$build/qhull-build" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$root/src/native/windows/toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" \
    -DBUILD_STATIC_LIBS=ON -DBUILD_SHARED_LIBS=ON -DBUILD_APPLICATIONS=OFF -DQHULL_ENABLE_TESTING=OFF
cmake --build "$build/qhull-build" --parallel "$CMAKE_BUILD_PARALLEL_LEVEL"
cmake --install "$build/qhull-build"

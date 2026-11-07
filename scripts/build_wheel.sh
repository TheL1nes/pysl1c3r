#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_directory"
build_directory="$(realpath -m -- "${SLICER_ENGINE_BUILD_DIRECTORY:-$project_directory/build/native}")"
prusa_source="$(realpath -m -- "${SLICER_ENGINE_PRUSA_SOURCE:-$build_directory/prusa-source}")"
orca_source="$(realpath -m -- "${SLICER_ENGINE_ORCA_SOURCE:-$build_directory/orca-source}")"
prusa_revision=69c8e569410efe82259e706cd09a05ea82da9359
orca_revision=f2d10a0b5760c142e532e09f26fabd485579234c

if [[ ! -d "$prusa_source/.git" ]]; then
    git init "$prusa_source"
    git -C "$prusa_source" remote add origin https://github.com/prusa3d/PrusaSlicer.git
    git -C "$prusa_source" fetch --depth 1 origin "$prusa_revision"
    git -C "$prusa_source" checkout --detach FETCH_HEAD
fi
if [[ ! -d "$orca_source/.git" ]]; then
    git init "$orca_source"
    git -C "$orca_source" remote add origin https://github.com/SoftFever/OrcaSlicer.git
    git -C "$orca_source" fetch --depth 1 origin "$orca_revision"
    git -C "$orca_source" checkout --detach FETCH_HEAD
fi
[[ "$(git -c safe.directory="$prusa_source" -C "$prusa_source" rev-parse HEAD)" == "$prusa_revision" ]]
[[ "$(git -c safe.directory="$orca_source" -C "$orca_source" rev-parse HEAD)" == "$orca_revision" ]]

if [[ -z "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-}" ]]; then
    cmake -S "$prusa_source/deps" -B "$build_directory/prusa-deps" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DPrusaSlicer_deps_SELECT_ALL=OFF \
        -DPrusaSlicer_deps_SELECT_LibBGCode=ON \
        -DPrusaSlicer_deps_SELECT_heatshrink=ON \
        -DPrusaSlicer_deps_SELECT_NanoSVG=ON
    cmake --build "$build_directory/prusa-deps" --parallel 1
fi
prusa_deps_prefix="$(realpath -m -- "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-$build_directory/prusa-deps/destdir/usr/local}")"
settings=(
    -C "build-dir=$build_directory/package"
    -C "cmake.define.SLICER_ENGINE_PRUSA_SOURCE=$prusa_source"
    -C "cmake.define.SLICER_ENGINE_ORCA_SOURCE=$orca_source"
    -C "cmake.define.CMAKE_PREFIX_PATH=$prusa_deps_prefix"
    -C "cmake.define.OPENVDB_FIND_MODULE_PATH=/usr/lib/x86_64-linux-gnu/cmake/OpenVDB"
    -C "cmake.define.LIBNOISE_LIBRARY=/usr/lib/libnoise.so"
)
uv build --wheel --out-dir "${1:-dist}" "${settings[@]}"
uv build --sdist --out-dir "${1:-dist}"

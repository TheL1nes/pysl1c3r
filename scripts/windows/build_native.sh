#!/usr/bin/env bash
set -euo pipefail

backend="${1:?expected prusa, orca or dragonfruit}"
case "$backend" in
    prusa|orca|dragonfruit) ;;
    *) echo "Unknown backend: $backend" >&2; exit 2 ;;
esac

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$root"
source "$root/scripts/windows/python_versions.sh"
export _PYTHON_HOST_PLATFORM=win-amd64
build="${SLICER_ENGINE_WINDOWS_BUILD_DIRECTORY:-$root/build/windows-native}"
deps="$build/dependencies"
stage="$build/stage"
python_dev="$build/python-dev-${SLICER_PYTHON_VERSION:-3.12}"
mkdir -p "$build"

if [[ "$backend" != dragonfruit ]]; then
    mkdir -p "$python_dev"
    curl -fsSL --retry 3 https://api.nuget.org/v3-flatcontainer/python/$SLICER_PYTHON_RELEASE/python.$SLICER_PYTHON_RELEASE.nupkg -o "$build/python-dev.zip"
    echo "$SLICER_PYTHON_DEV_SHA256  $build/python-dev.zip" | sha256sum -c -
    unzip -q "$build/python-dev.zip" -d "$python_dev"
    if [[ "${SLICER_ENGINE_WINDOWS_REUSE_DEPS:-0}" != 1 || ! -f "$deps/$backend/.build-complete" ]]; then
        SLICER_ENGINE_WINDOWS_DEPS_DIRECTORY="$deps" "$root/scripts/windows/build_dependencies.sh" "$backend"
        touch "$deps/$backend/.build-complete"
    fi
    prefix="$deps/$backend"
    cmake -S "$root" -B "$build/cmake" -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$root/src/native/windows/toolchain.cmake" \
        -DCMAKE_PREFIX_PATH="$prefix" -DCMAKE_INSTALL_PREFIX="$stage" \
        -DSLICER_ENGINE_BACKENDS="$backend" \
        -DSLICER_ENGINE_PRUSA_SOURCE="$deps/prusa-source" \
        -DSLICER_ENGINE_ORCA_SOURCE="$deps/orca-source" \
        -DSLIC3R_PCH=OFF \
        -DPython_EXECUTABLE="$(command -v python)" \
        -DPython_INCLUDE_DIR="$python_dev/tools/include" \
        -DPython_LIBRARY="$python_dev/tools/libs/python${SLICER_PYTHON_ABI}.lib" \
        -Dpybind11_DIR="$(python -m pybind11 --cmakedir)" \
        -DCMAKE_BUILD_TYPE=Release
    cmake --build "$build/cmake" --target "$backend" --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
    cmake --install "$build/cmake" --component python
    python -m build --wheel --no-isolation \
        -C "cmake.define.SLICER_ENGINE_NATIVE_DIRECTORY=$stage" \
        -C "cmake.define.SLICER_ENGINE_BACKENDS=$backend" \
        -C "cmake.define.CMAKE_TOOLCHAIN_FILE=$root/src/native/windows/toolchain.cmake"
else
    python -m build --wheel --no-isolation \
        -C "cmake.define.SLICER_ENGINE_BACKENDS=$backend" \
        -C "cmake.define.CMAKE_TOOLCHAIN_FILE=$root/src/native/windows/toolchain.cmake"
fi

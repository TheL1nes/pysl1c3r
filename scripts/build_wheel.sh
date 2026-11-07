#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_directory"
build_directory="${SLICER_ENGINE_BUILD_DIRECTORY:-$project_directory/build/native}"
mkdir -p "$build_directory"
build_directory="$(cd "$build_directory" && pwd)"
# Upstream dependency patches must not be interpreted relative to this repository.
export GIT_CEILING_DIRECTORIES="$build_directory${GIT_CEILING_DIRECTORIES:+:$GIT_CEILING_DIRECTORIES}"
prusa_source="${SLICER_ENGINE_PRUSA_SOURCE:-$build_directory/prusa-source}"
orca_source="${SLICER_ENGINE_ORCA_SOURCE:-$build_directory/orca-source}"
mkdir -p "$prusa_source" "$orca_source"
prusa_source="$(cd "$prusa_source" && pwd)"
orca_source="$(cd "$orca_source" && pwd)"
output_directory="${1:-dist}"
mkdir -p "$output_directory"
output_directory="$(cd "$output_directory" && pwd)"
export UV_PYTHON="${UV_PYTHON:-3.12}"
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
export CMAKE_POLICY_VERSION_MINIMUM="${CMAKE_POLICY_VERSION_MINIMUM:-3.5}"
platform="$(uname -s)"
prefix_path="${CMAKE_PREFIX_PATH:-}"
prefix_path="${prefix_path//:/;}"
platform_settings=()
dependency_settings=(
    -DPrusaSlicer_deps_SELECT_ALL=OFF
    -DPrusaSlicer_deps_SELECT_LibBGCode=ON
    -DPrusaSlicer_deps_SELECT_heatshrink=ON
    -DPrusaSlicer_deps_SELECT_NanoSVG=ON
    -DDEP_MAX_THREADS="$CMAKE_BUILD_PARALLEL_LEVEL"
)
case "$platform" in
    Darwin)
        export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-$(sw_vers -productVersion | cut -d. -f1).0}"
        platform_settings=(
            -DCMAKE_OSX_ARCHITECTURES="$(uname -m)"
            -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET"
            -DCMAKE_OSX_SYSROOT="$(xcrun --sdk macosx --show-sdk-path)"
        )
        for dependency in Boost CGAL Cereal Eigen EXPAT GLEW GMP JPEG MPFR NLopt OCCT OpenVDB PNG Qhull TBB Blosc OpenEXR json z3; do
            dependency_settings+=(-DPrusaSlicer_deps_SELECT_"$dependency"=ON)
        done
        brew_prefix="$(brew --prefix)"
        prefix_path="$(brew --prefix openssl@3);$(brew --prefix freetype);$brew_prefix${prefix_path:+;$prefix_path}"
        ;;
    Linux) ;;
    *) echo "Supported build hosts: Linux and macOS" >&2; exit 1 ;;
esac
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
        "${dependency_settings[@]}" "${platform_settings[@]}"
    cmake --build "$build_directory/prusa-deps" --parallel 1
    if [[ "$platform" == Darwin ]]; then
        cmake -S "$project_directory/src/native/deps" -B "$build_directory/orca-extra-deps" -G Ninja \
            -DSLICER_ENGINE_PRUSA_SOURCE="$prusa_source" \
            -DSLICER_ENGINE_ORCA_SOURCE="$orca_source" \
            -DSLICER_ENGINE_DEPS_PREFIX="$build_directory/prusa-deps/destdir/usr/local" \
            -DCMAKE_BUILD_TYPE=Release \
            "${platform_settings[@]}"
        cmake --build "$build_directory/orca-extra-deps" \
            --target dep_libnoise dep_GLFW --parallel 1
    fi
fi
prusa_deps_prefix="${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-$build_directory/prusa-deps/destdir/usr/local}"
prusa_deps_prefix="$(cd "$prusa_deps_prefix" && pwd)"
settings=(
    -C "build-dir=$build_directory/package"
    -C "cmake.define.SLICER_ENGINE_PRUSA_SOURCE=$prusa_source"
    -C "cmake.define.SLICER_ENGINE_ORCA_SOURCE=$orca_source"
    -C "cmake.define.CMAKE_PREFIX_PATH=$prusa_deps_prefix${prefix_path:+;$prefix_path}"
)
for setting in "${platform_settings[@]}"; do
    settings+=(-C "cmake.define.${setting#-D}")
done
if [[ "$platform" == Darwin ]]; then
    raw_wheels="$(mktemp -d)"
    trap 'rm -rf -- "$raw_wheels"' EXIT
    uv build --wheel --out-dir "$raw_wheels" "${settings[@]}"
    uvx --from 'delocate>=0.13,<1' delocate-wheel \
        --require-archs "$(uname -m)" -w "$output_directory" "$raw_wheels"/*.whl
else
    uv build --wheel --out-dir "$output_directory" "${settings[@]}"
fi
uv build --sdist --out-dir "$output_directory"

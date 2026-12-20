#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_directory"
backend="${SLICER_ENGINE_BACKEND:-all}"
case "$backend" in
    all|prusa|orca|dragonfruit) ;;
    *) echo "Unknown native backend: $backend" >&2; exit 1 ;;
esac
backend_selection="$backend"
if [[ "$backend" == all ]]; then
    backend_selection="prusa;orca;dragonfruit"
fi
backend_settings=(-C "cmake.define.SLICER_ENGINE_BACKENDS=$backend_selection")
if [[ -n "${SLICER_ENGINE_NATIVE_DIRECTORY:-}" ]]; then
    uv build --wheel --out-dir "${1:-dist}" \
        -C "cmake.define.SLICER_ENGINE_NATIVE_DIRECTORY=$SLICER_ENGINE_NATIVE_DIRECTORY" "${backend_settings[@]}"
    if [[ "$backend" == all ]]; then
        uv build --sdist --out-dir "${1:-dist}"
    fi
    exit 0
fi
build_directory="${SLICER_ENGINE_BUILD_DIRECTORY:-$project_directory/build/native}"
if [[ "$backend" != all && -z "${SLICER_ENGINE_BUILD_DIRECTORY:-}" ]]; then
    build_directory+="-$backend"
fi
mkdir -p "$build_directory"
build_directory="$(cd "$build_directory" && pwd)"
# Upstream dependency patches must not be interpreted relative to this repository.
export GIT_CEILING_DIRECTORIES="$build_directory${GIT_CEILING_DIRECTORIES:+:$GIT_CEILING_DIRECTORIES}"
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
        if [[ "$backend" != dragonfruit ]]; then
            for dependency in Boost CGAL Cereal Eigen EXPAT GLEW GMP JPEG MPFR NLopt OCCT OpenVDB PNG Qhull TBB Blosc OpenEXR json z3; do
                dependency_settings+=(-DPrusaSlicer_deps_SELECT_"$dependency"=ON)
            done
            brew_prefix="$(brew --prefix)"
            export PATH="$(brew --prefix texinfo)/bin:$PATH"
            prefix_path="${prefix_path:+$prefix_path;}$(brew --prefix openssl@3);$(brew --prefix freetype);$brew_prefix"
        fi
        ;;
    Linux) ;;
    *) echo "Supported build hosts: Linux and macOS" >&2; exit 1 ;;
esac
package_directory="$build_directory/package"
if [[ "$platform" == Darwin ]]; then
    package_directory+="-$(uv run --no-project python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
fi
settings=(-C "build-dir=$package_directory" "${backend_settings[@]}")
if [[ "$backend" != dragonfruit ]]; then
    prusa_source="${SLICER_ENGINE_PRUSA_SOURCE:-$build_directory/prusa-source}"
    orca_source="${SLICER_ENGINE_ORCA_SOURCE:-$build_directory/orca-source}"
    mkdir -p "$prusa_source"
    prusa_source="$(cd "$prusa_source" && pwd)"
    prusa_revision="$(cat "$project_directory/src/native/core/prusa-revision.txt")"

    if [[ ! -d "$prusa_source/.git" ]]; then
        git init "$prusa_source"
        git -C "$prusa_source" remote add origin https://github.com/prusa3d/PrusaSlicer.git
        git -C "$prusa_source" fetch --depth 1 origin "$prusa_revision"
        git -C "$prusa_source" checkout --detach FETCH_HEAD
    fi
    if [[ "$(git -c safe.directory="$prusa_source" -C "$prusa_source" rev-parse HEAD)" != "$prusa_revision" ]]; then
        echo "Prusa source revision mismatch: $prusa_source (expected $prusa_revision)" >&2
        exit 1
    fi
    if [[ "$backend" != prusa ]]; then
        mkdir -p "$orca_source"
        orca_source="$(cd "$orca_source" && pwd)"
        orca_revision="$(cat "$project_directory/src/native/core/orca-revision.txt")"
        if [[ ! -d "$orca_source/.git" ]]; then
            git init "$orca_source"
            git -C "$orca_source" remote add origin https://github.com/SoftFever/OrcaSlicer.git
            git -C "$orca_source" fetch --depth 1 origin "$orca_revision"
            git -C "$orca_source" checkout --detach FETCH_HEAD
        fi
        if [[ "$(git -c safe.directory="$orca_source" -C "$orca_source" rev-parse HEAD)" != "$orca_revision" ]]; then
            echo "Orca source revision mismatch: $orca_source (expected $orca_revision)" >&2
            exit 1
        fi
    fi

    if [[ -z "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-}" ]]; then
        if [[ "$platform" == Darwin ]]; then
            cp "$project_directory/src/native/core/boost-locale-source-group.patch" \
                "$prusa_source/deps/+Boost/locale-source-group.patch"
            for dependency_patch in gmp-download boost-dependency macos-dynamic-dependencies macos-dynamic-occt macos-dynamic-tbb; do
                patch_path="$project_directory/src/native/core/$dependency_patch.patch"
                if ! git -C "$prusa_source" apply --reverse --check "$patch_path" 2>/dev/null; then
                    git -C "$prusa_source" apply "$patch_path"
                fi
            done
        fi
        cmake -S "$prusa_source/deps" -B "$build_directory/prusa-deps" -G Ninja \
            -DCMAKE_BUILD_TYPE=Release \
            "${dependency_settings[@]}" "${platform_settings[@]}"
        cmake --build "$build_directory/prusa-deps" --parallel 1
    fi
    prusa_deps_prefix="${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-$build_directory/prusa-deps/destdir/usr/local}"
    prusa_deps_prefix="$(cd "$prusa_deps_prefix" && pwd)"
    if [[ "$platform" == Darwin ]]; then
        for library in gmp mpfr nlopt; do
            if [[ ! -f "$prusa_deps_prefix/lib/lib$library.dylib" || -f "$prusa_deps_prefix/lib/lib$library.a" ]]; then
                echo "Expected dynamic-only $library in $prusa_deps_prefix; rebuild dependencies in a clean directory" >&2
                exit 1
            fi
        done
        if [[ ! -f "$prusa_deps_prefix/lib/libTKernel.dylib" || -f "$prusa_deps_prefix/lib/libTKernel.a" ]]; then
            echo "Expected dynamic-only Open CASCADE in $prusa_deps_prefix; rebuild dependencies in a clean directory" >&2
            exit 1
        fi
    fi
    settings+=(-C "cmake.define.CMAKE_PREFIX_PATH=$prusa_deps_prefix${prefix_path:+;$prefix_path}")
    if [[ "$backend" != prusa ]]; then
        orca_deps_prefix="${SLICER_ENGINE_ORCA_DEPS_PREFIX:-$build_directory/orca-deps}"
        if [[ -z "${SLICER_ENGINE_ORCA_DEPS_PREFIX:-}" ]]; then
            cmake -S "$project_directory/src/native/deps" -B "$build_directory/orca-extra-deps" -G Ninja \
                -DSLICER_ENGINE_PRUSA_SOURCE="$prusa_source" \
                -DSLICER_ENGINE_ORCA_SOURCE="$orca_source" \
                -DSLICER_ENGINE_DEPS_PREFIX="$orca_deps_prefix" \
                -DCMAKE_PREFIX_PATH="$prusa_deps_prefix${prefix_path:+;$prefix_path}" \
                -DCMAKE_BUILD_TYPE=Release \
                "${platform_settings[@]}"
            orca_dependency_targets=(dep_Eigen dep_Draco dep_CGAL dep_EXPAT dep_Assimp dep_OpenCV dep_OCCT)
            if [[ "$platform" == Darwin ]]; then
                orca_dependency_targets+=(dep_libnoise dep_GLFW)
            fi
            cmake --build "$build_directory/orca-extra-deps" --target "${orca_dependency_targets[@]}" --parallel 1
        fi
        orca_deps_prefix="$(cd "$orca_deps_prefix" && pwd)"
        if [[ "$platform" == Darwin && ( ! -f "$orca_deps_prefix/lib/libnoise.dylib" || -f "$orca_deps_prefix/lib/liblibnoise_static.a" ) ]]; then
            echo "Expected dynamic-only libnoise in $orca_deps_prefix; rebuild dependencies in a clean directory" >&2
            exit 1
        fi
        if [[ "$platform" == Darwin && ( ! -f "$orca_deps_prefix/lib/occt/libTKernel.dylib" || -f "$orca_deps_prefix/lib/occt/libTKernel.a" ) ]]; then
            echo "Expected dynamic-only Open CASCADE in $orca_deps_prefix; rebuild dependencies in a clean directory" >&2
            exit 1
        fi
        if [[ "$platform" == Linux && ! -f "$orca_deps_prefix/lib/occt/libTKernel.so" ]]; then
            echo "Expected shared Open CASCADE in $orca_deps_prefix; rebuild dependencies" >&2
            exit 1
        fi
        settings+=(-C "cmake.define.SLICER_ENGINE_ORCA_DEPS_PREFIX=$orca_deps_prefix")
    fi
    if [[ "$backend" != orca ]]; then
        settings+=(-C "cmake.define.SLICER_ENGINE_PRUSA_SOURCE=$prusa_source")
    fi
    if [[ "$backend" != prusa ]]; then
        settings+=(-C "cmake.define.SLICER_ENGINE_ORCA_SOURCE=$orca_source")
    fi
fi
for setting in "${platform_settings[@]}"; do
    settings+=(-C "cmake.define.${setting#-D}")
done
if [[ "$platform" == Darwin ]]; then
    raw_wheels="$(mktemp -d)"
    trap 'rm -rf -- "$raw_wheels"' EXIT
    case "$backend" in
        prusa|orca) library_directory="engines/${backend}_slicer/.dylibs" ;;
        dragonfruit) library_directory="engines/dragonfruit/.dylibs" ;;
        all) library_directory="engines/lib" ;;
    esac
    uv build --wheel --out-dir "$raw_wheels" "${settings[@]}"
    uvx --from 'delocate>=0.13,<1' delocate-wheel \
        --require-archs "$(uname -m)" --lib-sdir "$library_directory" \
        -w "$output_directory" "$raw_wheels"/*.whl
else
    uv build --wheel --out-dir "$output_directory" "${settings[@]}"
fi
if [[ "$backend" == all ]]; then
    uv build --sdist --out-dir "$output_directory"
fi

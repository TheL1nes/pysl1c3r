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
platform="$(uname -s)"
if [[ "$backend" == all ]]; then
    backend_selection="prusa;orca;dragonfruit"
fi
backend_settings=(-C "cmake.define.SLICER_ENGINE_BACKENDS=$backend_selection")
if [[ -n "${SLICER_ENGINE_NATIVE_DIRECTORY:-}" ]]; then
    if [[ -n "${SLICER_ENGINE_UVTOOLS_BUNDLE:-}" ]]; then
        backend_settings+=(-C "cmake.define.SLICER_ENGINE_UVTOOLS_BUNDLE=$SLICER_ENGINE_UVTOOLS_BUNDLE")
    fi
    if [[ "$platform" == Darwin ]]; then
        bash scripts/check_macos_shared_links.sh "$SLICER_ENGINE_NATIVE_DIRECTORY" "$backend"
        export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-$(sw_vers -productVersion | cut -d. -f1).0}"
        output_directory="${1:-dist}"
        mkdir -p "$output_directory"
        output_directory="$(cd "$output_directory" && pwd)"
        raw_wheels="$(mktemp -d)"
        trap 'rm -rf -- "$raw_wheels"' EXIT
        uv build --wheel --out-dir "$raw_wheels" \
            -C "cmake.define.SLICER_ENGINE_NATIVE_DIRECTORY=$SLICER_ENGINE_NATIVE_DIRECTORY" "${backend_settings[@]}"
        uvx --from 'delocate>=0.13,<1' delocate-wheel \
            --require-archs "$(uname -m)" -w "$output_directory" "$raw_wheels"/*.whl
    else
        uv build --wheel --out-dir "${1:-dist}" \
            -C "cmake.define.SLICER_ENGINE_NATIVE_DIRECTORY=$SLICER_ENGINE_NATIVE_DIRECTORY" "${backend_settings[@]}"
    fi
    uv build --sdist --out-dir "${1:-dist}"
    exit 0
fi
temporary_directory="$(mktemp -d)"
trap 'rm -rf -- "$temporary_directory"' EXIT
if [[ "$backend" == all && -z "${SLICER_ENGINE_UVTOOLS_BUNDLE:-}" ]]; then
    bash scripts/uvtools/build_native.sh "$temporary_directory/uvtools-wheel"
    uv run --no-project --python "${UV_PYTHON:-3.12}" python scripts/native_artifacts.py pack uvtools \
        "$temporary_directory"/uvtools-wheel/*.whl "$temporary_directory/uvtools.tar.gz"
    mkdir -p "$temporary_directory/uvtools"
    tar -xzf "$temporary_directory/uvtools.tar.gz" -C "$temporary_directory/uvtools"
    SLICER_ENGINE_UVTOOLS_BUNDLE="$temporary_directory/uvtools/pysl1c3r/engines/uvtools"
fi
if [[ -n "${SLICER_ENGINE_UVTOOLS_BUNDLE:-}" ]]; then
    backend_settings+=(-C "cmake.define.SLICER_ENGINE_UVTOOLS_BUNDLE=$SLICER_ENGINE_UVTOOLS_BUNDLE")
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
        macos_sdk="$(xcrun --sdk macosx --show-sdk-path)"
        platform_settings=(
            -DCMAKE_OSX_ARCHITECTURES="$(uname -m)"
            -DCMAKE_OSX_DEPLOYMENT_TARGET="$MACOSX_DEPLOYMENT_TARGET"
            -DCMAKE_OSX_SYSROOT="$macos_sdk"
        )
        if [[ "$backend" != dragonfruit ]]; then
            platform_settings+=(-DLIBLZMA_LIBRARY_RELEASE="$macos_sdk/usr/lib/liblzma.tbd")
            for dependency in Boost CGAL Cereal Eigen EXPAT GLEW GMP JPEG MPFR NLopt OCCT OpenVDB PNG Qhull TBB Blosc OpenEXR json z3; do
                dependency_settings+=(-DPrusaSlicer_deps_SELECT_"$dependency"=ON)
            done
            brew_prefix="$(brew --prefix)"
            export PATH="$(brew --prefix texinfo)/bin:$PATH"
            prefix_path="$(brew --prefix openssl@3);$(brew --prefix freetype);$brew_prefix${prefix_path:+;$prefix_path}"
        fi
        ;;
    Linux) ;;
    *) echo "Supported build hosts: Linux and macOS" >&2; exit 1 ;;
esac
settings=(-C "build-dir=$build_directory/package" "${backend_settings[@]}")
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
    uv run --no-project --python "$UV_PYTHON" python scripts/check_native_source.py prusa "$prusa_source"
    if [[ "$platform" == Darwin && -z "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-}" ]]; then
        dependency_patch="$project_directory/src/native/core/macos-shared-deps.patch"
        if ! git -c safe.directory="$prusa_source" -C "$prusa_source" apply --reverse --check "$dependency_patch" 2>/dev/null; then
            git -c safe.directory="$prusa_source" -C "$prusa_source" apply "$dependency_patch"
        fi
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
        uv run --no-project --python "$UV_PYTHON" python scripts/check_native_source.py orca "$orca_source"
    fi

    if [[ -z "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-}" ]]; then
        cmake -S "$prusa_source/deps" -B "$build_directory/prusa-deps" -G Ninja \
            -DCMAKE_BUILD_TYPE=Release \
            "${dependency_settings[@]}" "${platform_settings[@]}"
        cmake --build "$build_directory/prusa-deps" --parallel 1
    fi
    prusa_deps_prefix="${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-$build_directory/prusa-deps/destdir/usr/local}"
    prusa_deps_prefix="$(cd "$prusa_deps_prefix" && pwd)"
    if [[ "$platform" == Darwin ]]; then
        for library in gmp gmpxx mpfr nlopt; do
            [[ -f "$prusa_deps_prefix/lib/lib$library.dylib" ]] || {
                echo "Missing shared dependency: lib$library.dylib" >&2
                exit 1
            }
        done
        if [[ -z "${SLICER_ENGINE_PRUSA_DEPS_PREFIX:-}" ]]; then
            notices="$build_directory/macos-shared-notices"
            mkdir -p "$notices"
            if [[ -n "${SLICER_ENGINE_MACOS_NOTICES:-}" ]]; then
                cp -R "$SLICER_ENGINE_MACOS_NOTICES/." "$notices/"
            fi
            for library in "$prusa_deps_prefix"/lib/lib{gmp,gmpxx,mpfr,nlopt}*.dylib; do
                case "$(basename "$library")" in
                    libgmp*) license=gmp-6.2.1 ;;
                    libmpfr*) license=mpfr-4.2.1 ;;
                    libnlopt*) license=nlopt-2.5.0 ;;
                esac
                mkdir -p "$notices/$(basename "$library")"
                cp -R "$project_directory/src/native/licenses/prusa/$license/." "$notices/$(basename "$library")/"
            done
            export SLICER_ENGINE_MACOS_NOTICES="$notices"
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
                -DCMAKE_BUILD_TYPE=Release \
                "${platform_settings[@]}"
            orca_dependency_targets=(dep_Eigen dep_Draco dep_CGAL dep_EXPAT)
            if [[ "$platform" == Darwin ]]; then
                orca_dependency_targets+=(dep_libnoise dep_GLFW)
            fi
            cmake --build "$build_directory/orca-extra-deps" \
                --target "${orca_dependency_targets[@]}" --parallel 1
        fi
        orca_deps_prefix="$(cd "$orca_deps_prefix" && pwd)"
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
    raw_wheels="$temporary_directory/raw-wheels"
    mkdir -p "$raw_wheels"
    case "$backend" in
        prusa|orca) library_directory="engines/${backend}_slicer/.dylibs" ;;
        dragonfruit) library_directory="engines/dragonfruit/.dylibs" ;;
        all) library_directory="engines/lib" ;;
    esac
    uv build --wheel --out-dir "$raw_wheels" "${settings[@]}"
    if [[ "$backend" != dragonfruit ]]; then
        unzip -q "$raw_wheels"/*.whl 'pysl1c3r/engines/*/*.so' -d "$raw_wheels/native"
        bash scripts/check_macos_shared_links.sh "$raw_wheels/native" "$backend"
    fi
    uvx --from 'delocate>=0.13,<1' delocate-wheel \
        --require-archs "$(uname -m)" --lib-sdir "$library_directory" \
        -w "$output_directory" "$raw_wheels"/*.whl
else
    uv build --wheel --out-dir "$output_directory" "${settings[@]}"
fi
if [[ "$backend" != dragonfruit ]]; then
    uv run --no-project --python "$UV_PYTHON" python scripts/check_native_source.py prusa "$prusa_source"
    if [[ "$backend" != prusa ]]; then
        uv run --no-project --python "$UV_PYTHON" python scripts/check_native_source.py orca "$orca_source"
    fi
fi
uv build --sdist --out-dir "$output_directory"

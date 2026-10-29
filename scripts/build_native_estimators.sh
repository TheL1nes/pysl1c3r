#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [ "${1:-}" != --container ]; then
    docker build -f "$project_directory/native/Dockerfile.estimators" \
        -t slicer-engine-estimator-build "$project_directory/native"
    docker run --rm -v "$project_directory:/workspace" \
        -e CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-1}" \
        slicer-engine-estimator-build bash /workspace/scripts/build_native_estimators.sh --container "$@"
    exit
fi
shift
target="${1:-all}"
case "$target" in all|prusa|orca) ;; *) printf 'Expected all, prusa or orca\n' >&2; exit 1 ;; esac
cache="$project_directory/.cache/native-estimate"
mkdir -p "$cache"
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-1}"

prepare_source() {
    local name="$1" url="$2" revision="$3"
    local source="$cache/$name"
    git config --global --add safe.directory "$source"
    if [ ! -d "$source/.git" ]; then
        git init "$source"
        git -C "$source" remote add origin "$url"
        git -C "$source" fetch --depth 1 origin "$revision"
        git -C "$source" checkout --detach FETCH_HEAD
    fi
    local git_command=(git -c "safe.directory=$source" -C "$source")
    test "$("${git_command[@]}" rev-parse HEAD)" = "$revision"
    if "${git_command[@]}" apply --check "$project_directory/native/$name-estimate.patch" 2>/dev/null; then
        "${git_command[@]}" apply "$project_directory/native/$name-estimate.patch"
    else
        "${git_command[@]}" apply --reverse --check "$project_directory/native/$name-estimate.patch"
    fi
}

if [ "$target" = all ] || [ "$target" = prusa ]; then
    prepare_source prusa https://github.com/prusa3d/PrusaSlicer.git 69c8e569410efe82259e706cd09a05ea82da9359
    cmake -S "$cache/prusa/deps" -B "$cache/prusa-deps" -G Ninja \
        -DPrusaSlicer_deps_SELECT_ALL=OFF -DPrusaSlicer_deps_SELECT_LibBGCode=ON \
        -DPrusaSlicer_deps_SELECT_heatshrink=ON -DPrusaSlicer_deps_SELECT_NanoSVG=ON \
        '-DPrusaSlicer_deps_PLATFORM_PACKAGES=Boost;ZLIB' -DCMAKE_BUILD_TYPE=Release
    cmake --build "$cache/prusa-deps"
    prefix="$cache/prusa-deps/destdir/usr/local"
    cmake -S "$cache/prusa" -B "$cache/prusa-build" -G Ninja \
        -DSLIC3R_GUI=OFF -DSLIC3R_ENABLE_FORMAT_STEP=OFF -DSLIC3R_BUILD_TESTS=OFF \
        -DSLIC3R_STATIC=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$prefix" \
        -DOPENVDB_FIND_MODULE_PATH=/usr/lib/x86_64-linux-gnu/cmake/OpenVDB \
        -DZ3_DIR="$project_directory/native/cmake" -DCMAKE_CXX_FLAGS="-I$prefix/include"
    cmake --build "$cache/prusa-build" --target PrusaSlicer
    bash "$project_directory/scripts/build_estimate_appimage.sh" prusa
fi

if [ "$target" = all ] || [ "$target" = orca ]; then
    prepare_source orca https://github.com/SoftFever/OrcaSlicer.git f2d10a0b5760c142e532e09f26fabd485579234c
    # FLATPAK enables upstream's explicit WebKit/X11 linkage for shared libraries.
    cmake -S "$cache/orca" -B "$cache/orca-build" -G Ninja \
        -DSLIC3R_GUI=ON -DSLIC3R_STATIC=OFF -DSLIC3R_GTK=3 -DBUILD_TESTS=OFF \
        -DCMAKE_BUILD_TYPE=Release -DFLATPAK=ON \
        -DOPENVDB_FIND_MODULE_PATH=/usr/lib/x86_64-linux-gnu/cmake/OpenVDB \
        -DLIBNOISE_LIBRARY=/usr/lib/libnoise.so
    cmake --build "$cache/orca-build" --target OrcaSlicer
    bash "$project_directory/scripts/build_estimate_appimage.sh" orca
fi

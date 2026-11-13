#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
if [[ $# -ne 1 ]]; then
    printf 'Usage: %s OUTPUT_DIRECTORY\n' "$0" >&2
    exit 1
fi
mkdir -p "$1"
output="$(cd "$1" && pwd -P)"
if compgen -G "$output/*.whl" > /dev/null; then
    printf 'Output already contains a wheel: %s\n' "$output" >&2
    exit 1
fi
build_root="${UVTOOLS_BUILD_ROOT:-$project_directory/build/uvtools-native}"
mkdir -p "$build_root"
build_root="$(cd "$build_root" && pwd -P)"
revision="$(cat "$project_directory/scripts/uvtools/source-revision.txt")"
read -r sdk_version runtime_version < "$project_directory/scripts/uvtools/dotnet-version.txt"
if [[ -z "${UVTOOLS_SOURCE:-}" ]]; then
    UVTOOLS_SOURCE="$build_root/source-$revision"
    if [[ ! -d "$UVTOOLS_SOURCE/.git" ]]; then
        git init "$UVTOOLS_SOURCE"
        git -C "$UVTOOLS_SOURCE" remote add origin https://github.com/sn4k3/UVtools.git
    fi
    if ! git -C "$UVTOOLS_SOURCE" rev-parse --verify HEAD > /dev/null 2>&1; then
        git -C "$UVTOOLS_SOURCE" fetch --depth 1 origin "$revision"
        git -C "$UVTOOLS_SOURCE" checkout --detach FETCH_HEAD
    fi
fi
if [[ -z "${DOTNET_ROOT:-}" ]]; then
    DOTNET_ROOT="$build_root/dotnet-$sdk_version"
    if [[ ! -x "$DOTNET_ROOT/dotnet" || ! -d "$DOTNET_ROOT/shared/Microsoft.NETCore.App/$runtime_version" ]]; then
        installer="$(mktemp)"
        trap 'rm -f -- "$installer"' EXIT
        curl --fail --location --silent --show-error https://dot.net/v1/dotnet-install.sh -o "$installer"
        bash "$installer" --version "$sdk_version" --install-dir "$DOTNET_ROOT" --no-path \
            --azure-feed https://dotnetcli.azureedge.net/dotnet
        rm -f -- "$installer"
        trap - EXIT
    fi
fi
export UVTOOLS_SOURCE DOTNET_ROOT
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT
uv venv "$build/venv" --python "${UV_PYTHON:-3.12}"
uv pip install --python "$build/venv/bin/python" 'pybind11==3.1.0' 'pydantic==2.12.4'
export PYTHON="$build/venv/bin/python"
bash "$project_directory/scripts/uvtools/build_bundle.sh" "$build/bundle"
bash "$project_directory/scripts/uvtools/check_bundle.sh" "$build/bundle"
uv build "$project_directory" --wheel --python "$PYTHON" --out-dir "$output" \
    -C 'cmake.define.SLICER_ENGINE_BACKENDS=' \
    -C "cmake.define.SLICER_ENGINE_UVTOOLS_BUNDLE=$build/bundle"

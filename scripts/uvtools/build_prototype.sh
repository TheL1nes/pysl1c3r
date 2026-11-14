#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
: "${UVTOOLS_SOURCE:?Set UVTOOLS_SOURCE to a UVtools source checkout}"
: "${DOTNET_ROOT:?Set DOTNET_ROOT to a .NET 10 SDK installation}"
uvtools_source="$(cd "$UVTOOLS_SOURCE" && pwd -P)"
dotnet_root="$(cd "$DOTNET_ROOT" && pwd -P)"
python="${PYTHON:-python3}"
mode="${1:-hostfxr}"
output="${UVTOOLS_PROTOTYPE_OUTPUT:-$project_directory/build/uvtools-prototype}"
revision="$(cat "$project_directory/scripts/uvtools/source-revision.txt")"
read -r sdk_version runtime_version < "$project_directory/scripts/uvtools/dotnet-version.txt"
if [[ "$("$dotnet_root/dotnet" --version)" != "$sdk_version" ]] || \
   [[ ! -d "$dotnet_root/shared/Microsoft.NETCore.App/$runtime_version" ]]; then
    printf 'Expected .NET SDK %s and runtime %s\n' "$sdk_version" "$runtime_version" >&2
    exit 1
fi
if [[ "$(git -C "$uvtools_source" rev-parse HEAD)" != "$revision" ]]; then
    printf 'Expected UVtools revision %s\n' "$revision" >&2
    exit 1
fi
if ! git -C "$uvtools_source" diff --quiet || ! git -C "$uvtools_source" diff --cached --quiet; then
    printf 'UVtools source checkout has tracked modifications\n' >&2
    exit 1
fi
patched_source="$(mktemp -d)"
trap 'rm -rf -- "$patched_source"' EXIT
git -C "$uvtools_source" archive HEAD | tar -x -C "$patched_source"
git -C "$patched_source" apply "$project_directory/src/native/uvtools/ctb-stored-settings.patch"
uvtools_source="$patched_source"
case "$(uname -s):$(uname -m)" in
    Linux:x86_64) rid="linux-x64" ;;
    Darwin:arm64) rid="osx-arm64" ;;
    *) printf 'Unsupported platform\n' >&2; exit 1 ;;
esac
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
project="$project_directory/src/native/uvtools/prototype/Probe.csproj"
case "$mode" in
    hostfxr)
        "$dotnet_root/dotnet" build "$project" -r "$rid" -c Release -o "$output" \
            --artifacts-path "$output/artifacts" -p:UvtoolsSource="$uvtools_source"
        native="$dotnet_root/packs/Microsoft.NETCore.App.Host.$rid/$runtime_version/runtimes/$rid/native"
        read -r -a includes <<< "$("$python" -m pybind11 --includes)"
        linker=(-ldl)
        if [[ "$rid" == osx-arm64 ]]; then
            linker=(-undefined dynamic_lookup)
        fi
        "${CXX:-c++}" -std=c++17 -O2 -shared -fPIC "${includes[@]}" -I "$native" \
            "$project_directory/src/native/uvtools/prototype/bindings.cpp" \
            "$native/libnethost.a" "${linker[@]}" -o "$output/uvtools_probe.so"
        ;;
    aot)
        "$dotnet_root/dotnet" publish "$project" -r "$rid" -c Release -o "$output" \
            --artifacts-path "$output/artifacts" \
            -p:UvtoolsSource="$uvtools_source" -p:PublishAot=true -p:NativeLib=Shared \
            -p:PreserveDynamicTypes="${UVTOOLS_PRESERVE_DYNAMIC_TYPES:-false}" --self-contained true
        ;;
    *) printf 'Usage: %s [hostfxr|aot]\n' "$0" >&2; exit 1 ;;
esac

#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
: "${UVTOOLS_SOURCE:?Set UVTOOLS_SOURCE to the pinned UVtools source checkout}"
: "${DOTNET_ROOT:?Set DOTNET_ROOT to a .NET 10 SDK installation}"
if [[ $# -ne 1 ]]; then
    printf 'Usage: %s NEW_OUTPUT_DIRECTORY\n' "$0" >&2
    exit 1
fi
output="$1"
if [[ -e "$output" || -L "$output" ]]; then
    printf 'Output already exists: %s\n' "$output" >&2
    exit 1
fi
case "$(uname -s):$(uname -m)" in
    Linux:x86_64) rid=linux-x64 ;;
    Darwin:arm64) rid=osx-arm64 ;;
    *) printf 'Unsupported platform\n' >&2; exit 1 ;;
esac
runtime_version="$("$DOTNET_ROOT/dotnet" --list-runtimes | awk '$1 == "Microsoft.NETCore.App" && $2 ~ /^10\./ {v=$2} END {print v}')"
if [[ -z "$runtime_version" ]]; then
    printf 'A .NET 10 runtime is required\n' >&2
    exit 1
fi
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT
UVTOOLS_PROTOTYPE_OUTPUT="$build" bash "$project_directory/scripts/uvtools/build_prototype.sh" hostfxr
mkdir "$output"
mkdir -p "$output/dotnet/host" "$output/dotnet/shared/Microsoft.NETCore.App" "$output/runtimes/$rid" "$output/licenses"
mkdir -p "$output/dotnet/host/fxr"
cp -R "$DOTNET_ROOT/host/fxr/$runtime_version" "$output/dotnet/host/fxr/"
cp -R "$DOTNET_ROOT/shared/Microsoft.NETCore.App/$runtime_version" "$output/dotnet/shared/Microsoft.NETCore.App/"
if [[ -d "$build/runtimes/$rid/native" ]]; then
    cp -R "$build/runtimes/$rid/native" "$output/runtimes/$rid/"
fi
for file in "$build"/*.dll "$build"/*.json "$build"/*.so "$build"/*.dylib; do
    if [[ -f "$file" ]]; then cp "$file" "$output/"; fi
done
cp "$UVTOOLS_SOURCE/LICENSE" "$output/licenses/UVtools-LICENSE"
cp "$DOTNET_ROOT/LICENSE.txt" "$output/licenses/dotnet-LICENSE"
cp "$DOTNET_ROOT/ThirdPartyNotices.txt" "$output/licenses/dotnet-ThirdPartyNotices.txt"
printf 'UVTools prototype bundle: %s\n' "$output"

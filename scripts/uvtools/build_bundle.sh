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
read -r sdk_version runtime_version < "$project_directory/scripts/uvtools/dotnet-version.txt"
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
for file in "$build"/*.dll "$build"/*.json "$build"/*.so "$build"/*.so.* "$build"/*.dylib; do
    if [[ -f "$file" ]]; then cp "$file" "$output/"; fi
done
if [[ "$rid" == linux-x64 ]]; then
    ssl="$(ldconfig -p | awk '/libssl\.so\.3 \(libc6,x86-64\)/ { path=$NF } END { print path }')"
    if [[ -z "$ssl" || ! -f "$ssl" ]]; then
        printf 'OpenSSL 3 libssl is required to build the UVTools bundle\n' >&2
        exit 1
    fi
    if ! "${PYTHON:-python3}" - "$ssl" <<'PY'
import ctypes
import sys

library = ctypes.CDLL(sys.argv[1])
library.OpenSSL_version_num.restype = ctypes.c_ulong
sys.exit(library.OpenSSL_version_num() >> 28 != 3)
PY
    then
        printf 'UVTools requires an OpenSSL 3 build environment\n' >&2
        exit 1
    fi
    mkdir -p "$output/.dylibs"
    cp -L "$ssl" "$output/.dylibs/libssl.so.3"
    mkdir -p "$output/licenses/system-linux/openssl"
    cp /usr/share/doc/libssl3t64/copyright "$output/licenses/system-linux/openssl/copyright"
    cp /usr/share/common-licenses/Apache-2.0 "$output/licenses/system-linux/openssl/Apache-2.0"
fi
cp "$UVTOOLS_SOURCE/LICENSE" "$output/licenses/UVtools-LICENSE"
cp "$DOTNET_ROOT/LICENSE.txt" "$output/licenses/dotnet-LICENSE"
cp "$DOTNET_ROOT/ThirdPartyNotices.txt" "$output/licenses/dotnet-ThirdPartyNotices.txt"
"${PYTHON:-python3}" "$project_directory/scripts/uvtools/copy_licenses.py" \
    "$build/artifacts/obj/Probe/project.assets.json" "$output/licenses/nuget"
printf 'UVTools prototype bundle: %s\n' "$output"

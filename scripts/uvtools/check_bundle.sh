#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    printf 'Usage: %s BUNDLE_DIRECTORY\n' "$0" >&2
    exit 1
fi
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
bundle="$(cd "$1" && pwd -P)"
python="${PYTHON:-python3}"
temporary="$(mktemp -d)"
trap 'rm -rf -- "$temporary"' EXIT
cp -R "$bundle" "$temporary/bundle"
env -u DOTNET_ROOT -u DOTNET_ROOT_X64 -u DOTNET_ROOT_ARM64 \
    -u LD_LIBRARY_PATH -u DYLD_LIBRARY_PATH \
    DOTNET_MULTILEVEL_LOOKUP=0 PYTHONPATH="$temporary/bundle" \
    "$python" "$project_directory/scripts/uvtools/check_repair.py" \
    "$temporary/bundle/Probe.runtimeconfig.json" \
    "$temporary/bundle/Probe.dll" "$temporary/bundle/dotnet"

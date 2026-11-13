#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
if [[ $# -ne 1 ]]; then
    printf 'Usage: %s OUTPUT_DIRECTORY\n' "$0" >&2
    exit 1
fi
mkdir -p "$1"
output="$(cd "$1" && pwd -P)"
python="${PYTHON:-python3}"
UVTOOLS_PROTOTYPE_OUTPUT="$output" bash "$project_directory/scripts/uvtools/build_prototype.sh" aot
read -r -a includes <<< "$("$python" -m pybind11 --includes)"
case "$(uname -s)" in
    Linux) linker=(-ldl) ;;
    Darwin) linker=(-undefined dynamic_lookup) ;;
    *) printf 'Unsupported platform\n' >&2; exit 1 ;;
esac
"${CXX:-c++}" -std=c++17 -O2 -shared -fPIC "${includes[@]}" \
    "$project_directory/src/native/uvtools/prototype/aot_bindings.cpp" \
    "${linker[@]}" -o "$output/uvtools_aot_probe.so"

#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

map="$1"
module_dir="$2"
libdir="$3"
shift 3
occt=("$@")
shopt -s nullglob
modules=("$module_dir"/orca*.so "$module_dir"/libpysl1c3r_orca*.so)
if (( ${#occt[@]} == 0 )); then
    echo "No Open CASCADE libraries found for Orca" >&2
    exit 1
fi
if (( ${#modules[@]} == 0 )); then
    echo "No Orca native libraries found" >&2
    exit 1
fi

nm -D --defined-only -P "${occt[@]}" |
    awk '$2 ~ /^[A-Za-z]$/ && $2 != "A" {sub(/@.*/, "", $1); print $1}' |
    sort -u > "$map.exports"
find "$libdir" -maxdepth 1 -type f ! -name 'libTK*' -print0 |
    xargs -0 -r nm -D --defined-only -P |
    awk '$2 ~ /^[A-Za-z]$/ && $2 != "A" {sub(/@.*/, "", $1); print $1}' |
    sort -u > "$map.exclusions"
comm -23 "$map.exports" "$map.exclusions" |
    awk '{print $0, "pysl1c3r_occt8_" $0}' > "$map"
if [[ ! -s "$map" ]]; then
    echo "Open CASCADE symbol map is empty" >&2
    exit 1
fi

for library in "${occt[@]}" "${modules[@]}"; do
    patchelf --rename-dynamic-symbols "$map" "$library"
done

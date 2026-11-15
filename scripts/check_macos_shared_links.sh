#!/usr/bin/env bash
set -euo pipefail
directory="${1:?Expected a native directory}"
backend="${2:?Expected a backend}"
case "$backend" in
    all) backends=(prusa orca) ;;
    prusa|orca) backends=("$backend") ;;
    dragonfruit) exit 0 ;;
    *) echo "Unknown native backend: $backend" >&2; exit 1 ;;
esac
for engine in "${backends[@]}"; do
    bindings=("$directory/pysl1c3r/engines/${engine}_slicer/${engine}"*.so)
    if [[ ${#bindings[@]} != 1 || ! -f "${bindings[0]}" ]]; then
        echo "Expected one macOS $engine binding" >&2
        exit 1
    fi
    dependencies="$(otool -L "${bindings[0]}")"
    for library in gmp gmpxx mpfr nlopt; do
        if ! grep -Eq "/lib${library}([.][[:alnum:]_-]+)*[.]dylib([[:space:]]|$)" <<< "$dependencies"; then
            echo "macOS $engine must link shared lib$library; use a fresh SLICER_ENGINE_BUILD_DIRECTORY when changing dependency prefixes" >&2
            exit 1
        fi
    done
done

#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cache="$project_directory/.cache/native-estimate"
name="${1:?Pass prusa or orca}"
case "$name" in
    prusa)
        filename=PrusaSlicer-2.9.4-x86_64.AppImage
        base_sha256=0641e1489eddba9a01b445c931f26cf06d68b589148c1a950e8c3ca561b92567
        base_url=https://github.com/gneiss15/PrusaSlicer.AppImage/releases/download/2.9.4/PrusaSlicer-2.9.4-x86_64_GN.AppImage
        binary="$cache/prusa-build/src/prusa-slicer"
        ;;
    orca)
        filename=OrcaSlicer-v2.3.1-x86_64.AppImage
        base_sha256=f199e5408914efdbbbfa4fd6752cd6ad4727209b488bc47bff9a0da5f053a701
        base_url=https://github.com/OrcaSlicer/OrcaSlicer/releases/download/v2.3.1/OrcaSlicer_Linux_AppImage_Ubuntu2404_V2.3.1.AppImage
        binary="$cache/orca-build/src/orca-slicer"
        ;;
    *) printf 'Expected prusa or orca\n' >&2; exit 1 ;;
esac
test -x "$binary"
mkdir -p "$cache/base" "$project_directory/.cache/appimage-tools"
base="$cache/base/$filename"
if [ ! -f "$base" ]; then
    curl --fail --location --silent --show-error "$base_url" --output "$base"
fi
printf '%s  %s\n' "$base_sha256" "$base" | sha256sum --check --status
chmod +x "$base"
tool="$project_directory/.cache/appimage-tools/appimagetool-x86_64.AppImage"
if [ ! -f "$tool" ]; then
    curl --fail --location --silent --show-error \
        https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage --output "$tool"
fi
printf '%s  %s\n' ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0 "$tool" | sha256sum --check --status
chmod +x "$tool"
work="$(mktemp -d "$cache/$name-package.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT
unsquashfs -processors 2 -no-progress -offset "$("$base" --appimage-offset)" -d "$work/AppDir" "$base"
python3 "$project_directory/native/package_estimator.py" "$name" "$work/AppDir" "$binary" "$cache/$name"
head -c "$("$tool" --appimage-offset)" "$tool" > "$work/runtime"
TMPDIR="$work" ARCH=x86_64 "$tool" --appimage-extract-and-run --runtime-file "$work/runtime" \
    --no-appstream --comp zstd --mksquashfs-opt -processors --mksquashfs-opt 2 \
    "$work/AppDir" "$work/$filename"
output="$project_directory/src/slicer_engine/resources/bin/$filename"
chmod +x "$work/$filename"
mv "$work/$filename" "$output"
(
    cd -- "$(dirname -- "$output")"
    sha256sum "$filename" > "$filename.sha256"
)
printf 'Created %s\n' "$output"

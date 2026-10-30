#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
binary="${1:-$project_directory/.cache/bin/dragonfruit-cli}"
output="${2:-$project_directory/src/slicer_engine/resources/bin/Dragonfruit-CLI-2.1.0-x86_64.AppImage}"
estimator="${3:-$project_directory/.cache/bin/dragonfruit-estimate}"
tool_directory="$project_directory/.cache/appimage-tools"
tool="$tool_directory/appimagetool-x86_64.AppImage"
tool_sha256=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
revision=8b551788384b3dd55aec1ea15701185d970bcc8b
asset_directory="$tool_directory/dragonfruit-$revision"

fetch_asset() {
    local path="$1" destination="$2" sha256="$3"
    if [ ! -f "$destination" ]; then
        curl --fail --location --silent --show-error \
            "https://raw.githubusercontent.com/Open-Resin-Alliance/DragonFruit/$revision/$path" \
            --output "$destination"
    fi
    printf '%s  %s\n' "$sha256" "$destination" | sha256sum --check --status
}

if [ "$(uname -m)" != x86_64 ]; then
    printf 'This package targets Linux x86_64.\n' >&2
    exit 1
fi
if [ ! -x "$binary" ]; then
    printf 'Pass an executable dragonfruit-cli binary as the first argument.\n' >&2
    exit 1
fi
mkdir -p "$asset_directory" "$(dirname -- "$output")"
if [ ! -f "$tool" ]; then
    curl --fail --location --silent --show-error \
        https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage \
        --output "$tool"
fi
printf '%s  %s\n' "$tool_sha256" "$tool" | sha256sum --check --status
chmod +x "$tool"
fetch_asset LICENSE "$asset_directory/LICENSE" \
    8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef
fetch_asset src-tauri/icons/icon.png "$asset_directory/dragonfruit.png" \
    93231f92fe05ac495ac06e506ce018fe91a257d41442afd07d95ea303d149c9d

work_directory="$(mktemp -d "$project_directory/.cache/dragonfruit-appimage.XXXXXX")"
trap 'rm -rf -- "$work_directory"' EXIT
app_directory="$work_directory/Dragonfruit.AppDir"
mkdir -p "$app_directory/usr/bin" "$app_directory/usr/lib" "$app_directory/usr/share/doc/dragonfruit-cli"
install -m 644 "$asset_directory/LICENSE" "$app_directory/usr/share/doc/dragonfruit-cli/LICENSE"
install -m 644 "$asset_directory/dragonfruit.png" "$app_directory/dragonfruit.png"
cat > "$app_directory/dragonfruit.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=DragonFruit CLI
Exec=dragonfruit-cli
Icon=dragonfruit
Terminal=true
Categories=Utility;
DESKTOP
install -m 755 "$binary" "$app_directory/usr/bin/dragonfruit-cli"
if [ -x "$estimator" ]; then
    install -m 755 "$estimator" "$app_directory/usr/bin/dragonfruit-estimate"
    install -m 644 "$project_directory/native/dragonfruit-estimate.rs" "$app_directory/usr/share/doc/dragonfruit-cli/dragonfruit-estimate.rs"
fi
cat > "$app_directory/AppRun" <<'APPRUN'
#!/bin/sh
set -eu
APPDIR="${APPDIR:-$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)}"
export LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [ "${1:-}" = estimate ]; then
    shift
    if [ ! -x "$APPDIR/usr/bin/dragonfruit-estimate" ]; then
        printf 'This AppImage does not include the native estimator.\n' >&2
        exit 78
    fi
    exec "$APPDIR/usr/bin/dragonfruit-estimate" "$@"
fi
exec "$APPDIR/usr/bin/dragonfruit-cli" "$@"
APPRUN
libgcc="${DRAGONFRUIT_LIBGCC:-$(gcc -print-file-name=libgcc_s.so.1)}"
install -m 644 "$libgcc" "$app_directory/usr/lib/libgcc_s.so.1"
chmod +x "$app_directory/AppRun"

python3 - "$binary" "$app_directory/usr/share/doc/dragonfruit-cli/build.json" "$app_directory" <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
import sys

info = json.loads(subprocess.check_output([sys.argv[1], 'info']))
if info.get('version') != '2.1.0':
    raise SystemExit('Expected DragonFruit CLI 2.1.0')
info['source_revision'] = '8b551788384b3dd55aec1ea15701185d970bcc8b'
info['source_url'] = 'https://github.com/Open-Resin-Alliance/DragonFruit/tree/' + info['source_revision']
extension = Path(sys.argv[3]) / 'usr/share/doc/dragonfruit-cli/dragonfruit-estimate.rs'
if extension.is_file():
    info['estimate_extension'] = {'version': 1, 'support_strategy': 'columns_v1', 'source_sha256': hashlib.sha256(extension.read_bytes()).hexdigest()}
with open(sys.argv[2], 'w') as stream:
    json.dump(info, stream, indent=2, sort_keys=True)
    stream.write('\n')
PY

# Reuse the immutable tool release's embedded runtime instead of a rolling download.
runtime_size="$("$tool" --appimage-offset)"
head -c "$runtime_size" "$tool" > "$work_directory/runtime-x86_64"
ARCH=x86_64 "$tool" --appimage-extract-and-run \
    --runtime-file "$work_directory/runtime-x86_64" \
    --no-appstream --comp zstd \
    --mksquashfs-opt -processors --mksquashfs-opt 2 \
    "$app_directory" "$output"
chmod +x "$output"
(
    cd -- "$(dirname -- "$output")"
    sha256sum "$(basename -- "$output")" > "$(basename -- "$output").sha256"
)
printf 'Created %s\n' "$output"

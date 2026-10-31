#!/usr/bin/env bash
set -euo pipefail

project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
revision=8b551788384b3dd55aec1ea15701185d970bcc8b
cache_directory="${XDG_CACHE_HOME:-$HOME/.cache}/slicer-engine"
source_directory="${DRAGONFRUIT_SOURCE_DIR:-$cache_directory/DragonFruit-$revision}"

if [ ! -d "$source_directory/.git" ]; then
    mkdir -p "$source_directory"
    git -C "$source_directory" init
    git -C "$source_directory" remote add origin https://github.com/Open-Resin-Alliance/DragonFruit.git
    git -C "$source_directory" fetch --depth 1 origin "$revision"
    git -C "$source_directory" checkout --detach FETCH_HEAD
fi
if [ "$(git -C "$source_directory" rev-parse HEAD)" != "$revision" ]; then
    printf 'Expected DragonFruit revision %s in %s\n' "$revision" "$source_directory" >&2
    exit 1
fi

git -C "$source_directory" submodule update --init --depth 1
node "$source_directory/scripts/generate-plugin-registry.mjs"
mkdir -p "$source_directory/rust/dragonfruit-cli/src/bin" "$project_directory/.cache/bin"
install -m 644 "$project_directory/native/dragonfruit-estimate.rs" "$source_directory/rust/dragonfruit-cli/src/bin/dragonfruit-estimate.rs"
(
    cd "$source_directory"
    CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" RUSTUP_TOOLCHAIN="${RUSTUP_TOOLCHAIN:-1.97.0}" \
        cargo build --locked --release --manifest-path rust/dragonfruit-cli/Cargo.toml \
        --target-dir "$source_directory/rust/dragonfruit-cli/target" \
        --bin dragonfruit-cli --bin dragonfruit-estimate
)
for binary in dragonfruit-cli dragonfruit-estimate; do
    install -m 755 "$source_directory/rust/dragonfruit-cli/target/release/$binary" "$project_directory/.cache/bin/$binary"
done
bash "$project_directory/scripts/build_dragonfruit_appimage.sh" \
    "$project_directory/.cache/bin/dragonfruit-cli" \
    "${1:-$project_directory/src/slicer_engine/resources/bin/Dragonfruit-CLI-2.1.0-x86_64.AppImage}" \
    "$project_directory/.cache/bin/dragonfruit-estimate"

#!/usr/bin/env bash
set -euo pipefail

: "${MACOSX_DEPLOYMENT_TARGET:?Set MACOSX_DEPLOYMENT_TARGET before building}"
prefix="$1"
work_directory="$2"
mkdir -p "$prefix" "$work_directory"
prefix="$(cd "$prefix" && pwd)"
work_directory="$(cd "$work_directory" && pwd)"

if [[ -f "$prefix/.complete" ]]; then
    exit 0
fi

cd "$work_directory"
curl --fail --location --retry 3 -o xz.tar.gz \
    https://github.com/tukaani-project/xz/releases/download/v5.8.5/xz-5.8.5.tar.gz
curl --fail --location --retry 3 -o openssl.tar.gz \
    https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz
printf '%s  %s\n' \
    7393bd41ebac79c9817547f27b599a55db5574978f5902453f5a9e6665fec789 xz.tar.gz \
    809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03 openssl.tar.gz | shasum -a 256 -c
tar -xzf xz.tar.gz
tar -xzf openssl.tar.gz

cd xz-5.8.5
./configure --prefix="$prefix" --disable-static --disable-doc --disable-scripts
make -j"${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
make install

cd "$work_directory/openssl-3.5.10"
./Configure darwin64-arm64-cc shared no-tests --prefix="$prefix" --openssldir="$prefix/ssl"
make -j"${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
make install_sw
touch "$prefix/.complete"

#!/usr/bin/env bash
set -euo pipefail
backend="${1:-all}"
case "$backend" in
    all|prusa|orca|dragonfruit) ;;
    *) echo "Unknown native backend: $backend" >&2; exit 1 ;;
esac
case "$(uname -s)" in
    Darwin)
        brew install cmake ninja pkgconf autoconf automake libtool uv rust
        if [[ "$backend" != dragonfruit ]]; then
            brew install freetype openssl@3 texinfo
        fi
        ;;
    Linux)
        apt-get update
        apt-get install -y --no-install-recommends \
            build-essential cmake ninja-build git pkg-config ca-certificates curl \
            python3.12 python3.12-dev python3.12-venv libatomic1
        if [[ "$backend" != dragonfruit ]]; then
            apt-get install -y --no-install-recommends \
                libboost-system-dev libboost-filesystem-dev libboost-thread-dev \
                libboost-log-dev libboost-locale-dev libboost-regex-dev \
                libboost-chrono-dev libboost-atomic-dev libboost-date-time-dev \
                libboost-iostreams-dev libboost-program-options-dev libboost-nowide-dev \
                libeigen3-dev libcereal-dev libtbb-dev \
                libcurl4-openssl-dev libexpat1-dev libpng-dev libglew-dev \
                libnlopt-dev libnlopt-cxx-dev libopenvdb-dev libqhull-dev \
                libgmp-dev libmpfr-dev libcgal-dev libz3-dev libdbus-1-dev \
                libjpeg-dev libssl-dev libfreetype-dev libfontconfig1-dev libglfw3-dev \
                nlohmann-json3-dev libocct-data-exchange-dev \
                libocct-visualization-dev libocct-ocaf-dev libnoise-dev
        fi
        ;;
    *) echo "Supported build hosts: Linux and macOS" >&2; exit 1 ;;
esac

#!/usr/bin/env bash
set -euo pipefail
case "$(uname -s)" in
    Darwin)
        brew install cmake ninja pkgconf autoconf automake libtool uv rust freetype openssl@3
        ;;
    Linux)
        apt-get update
        apt-get install -y --no-install-recommends \
            build-essential cmake ninja-build git pkg-config ca-certificates curl \
            python3.12 python3.12-dev python3.12-venv libatomic1 \
            libboost-all-dev libeigen3-dev libcereal-dev libtbb-dev \
            libcurl4-openssl-dev libexpat1-dev libpng-dev libglew-dev \
            libnlopt-dev libnlopt-cxx-dev libopenvdb-dev libqhull-dev \
            libgmp-dev libmpfr-dev libcgal-dev libz3-dev libdbus-1-dev \
            libjpeg-dev libssl-dev libfreetype-dev libfontconfig1-dev libglfw3-dev \
            nlohmann-json3-dev libopencv-dev libocct-data-exchange-dev \
            libocct-visualization-dev libocct-ocaf-dev libnoise-dev
        ;;
    *) echo "Supported build hosts: Linux and macOS" >&2; exit 1 ;;
esac

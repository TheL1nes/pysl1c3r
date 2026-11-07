#!/usr/bin/env bash
set -euo pipefail
docker run --rm slicer-engine-test pytest "$@"

#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
wheel_path="$(realpath -- "${1:?Usage: scripts/build_local_tests.sh path/to/slicer_engine.whl}")"
[[ -f "$wheel_path" && "$wheel_path" == *.whl ]] || { echo "Expected an existing wheel: $wheel_path" >&2; exit 1; }
shift
context_directory="$(mktemp -d)"
trap 'rm -rf -- "$context_directory"' EXIT
mkdir -p "$context_directory/src"
cp -- "$wheel_path" "$project_directory/uv.lock" "$project_directory/pyproject.toml" \
    "$project_directory/README.md" "$project_directory/LICENSE" \
    "$project_directory/.dockerignore" "$context_directory/"
tar -C "$project_directory/src" --exclude='tests/test_data/raw_data/*_stls' -cf - tests \
    | tar -C "$context_directory/src" -xf -
docker build --file "$project_directory/Dockerfile.test" --target tests -t slicer-engine-test "$@" "$context_directory"

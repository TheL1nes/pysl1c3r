#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_directory"
wheel_path="${1:?Usage: scripts/run_local_tests.sh path/to/slicer_engine.whl [pytest arguments]}"
[[ -f "$wheel_path" && "$wheel_path" == *.whl ]] || { echo "Expected an existing wheel: $wheel_path" >&2; exit 1; }
wheel_path="$(cd "$(dirname "$wheel_path")" && pwd)/$(basename "$wheel_path")"
shift
test_environment="$project_directory/build/test-venv"
UV_PROJECT_ENVIRONMENT="$test_environment" uv sync --frozen --no-install-project
uv pip install --python "$test_environment/bin/python" --reinstall --no-deps "$wheel_path"
suite_directory="$(mktemp -d)"
trap 'rm -rf -- "$suite_directory"' EXIT
mkdir -p "$suite_directory/scripts" "$suite_directory/src"
tar -C "$project_directory/src" --exclude='tests/test_data/raw_data/*_stls' -cf - tests \
    | tar -C "$suite_directory" -xf -
cp -R "$project_directory/src/native" "$suite_directory/src/native"
cp -R "$project_directory/scripts/schema_generation" "$suite_directory/scripts/schema_generation"
cp "$project_directory/scripts/native_artifacts.py" "$suite_directory/scripts/"
cp "$project_directory/scripts/uvtools/check_wheel.py" "$suite_directory/scripts/"
mkdir -p "$suite_directory/scripts/uvtools"
cp "$project_directory/scripts/uvtools/copy_licenses.py" "$suite_directory/scripts/uvtools/"
cp "$project_directory/pyproject.toml" "$suite_directory/"
cd "$suite_directory"
export PYTHONPATH="$suite_directory"
export PATH="$test_environment/bin:$PATH"
python -m pytest tests scripts/schema_generation "$@"
if [[ -f "$test_environment/lib/python3.12/site-packages/slicer_engine/engines/uvtools/uvtools_probe.so" ]]; then
    python scripts/check_wheel.py tests/test_data/models/sla/prusa-native-estimate.sl1 \
        tests/test_data/models/sla/cube-80-layers.ctb
fi
python -m pyright --pythonpath "$test_environment/bin/python" \
    "$test_environment/lib/python3.12/site-packages/slicer_engine" tests scripts/schema_generation

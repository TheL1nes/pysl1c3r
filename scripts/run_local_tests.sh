#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
wheel_path="${1:?Usage: scripts/run_local_tests.sh path/to/pysl1c3r.whl [pytest arguments]}"
[[ -f "$wheel_path" && "$wheel_path" == *.whl ]] || { echo "Expected an existing wheel: $wheel_path" >&2; exit 1; }
wheel_path="$(cd "$(dirname "$wheel_path")" && pwd)/$(basename "$wheel_path")"
shift
cd "$project_directory"
test_models=(
    "$project_directory/src/tests/test_data/raw_data/fdm_stls/75mm_frances (1).stl"
    "$project_directory/src/tests/test_data/raw_data/fdm_stls/CaliCat_Platform.stl"
    "$project_directory/src/tests/test_data/raw_data/fdm_stls/Alien.stl"
)
for model in "${test_models[@]}"; do
    [[ -f "$model" ]] || { echo "Full tests require model fixtures from a repository checkout: $model" >&2; exit 1; }
done
test_environment="$project_directory/build/test-venv"
UV_PROJECT_ENVIRONMENT="$test_environment" uv sync --frozen --no-install-project
uv pip install --python "$test_environment/bin/python" --reinstall --no-deps "$wheel_path"
suite_directory="$(mktemp -d)"
trap 'rm -rf -- "$suite_directory"' EXIT
mkdir -p "$suite_directory/scripts" "$suite_directory/src"
tar -C "$project_directory/src" --exclude='tests/test_data/raw_data/*_stls' -cf - tests \
    | tar -C "$suite_directory" -xf -
mkdir -p "$suite_directory/tests/test_data/raw_data/fdm_stls"
cp "${test_models[@]}" "$suite_directory/tests/test_data/raw_data/fdm_stls/"
cp -R "$project_directory/src/native" "$suite_directory/src/native"
cp -R "$project_directory/scripts/schema_generation" "$suite_directory/scripts/schema_generation"
cp "$project_directory/scripts/"*.py "$suite_directory/scripts/"
cp "$project_directory/scripts/check_macos_shared_links.sh" "$suite_directory/scripts/"
cp "$project_directory/scripts/build_wheel.sh" "$suite_directory/scripts/"
mkdir -p "$suite_directory/scripts/dragonfruit"
cp "$project_directory/scripts/dragonfruit/package_sources" "$suite_directory/scripts/dragonfruit/"
mkdir -p "$suite_directory/scripts/uvtools"
cp "$project_directory/scripts/uvtools/check_wheel.py" "$suite_directory/scripts/uvtools/"
cp "$project_directory/scripts/uvtools/copy_licenses.py" "$suite_directory/scripts/uvtools/"
cp "$project_directory/pyproject.toml" "$project_directory/CMakeLists.txt" "$suite_directory/"
cd "$suite_directory"
export PYTHONPATH="$suite_directory"
export PATH="$test_environment/bin:$PATH"
python -m pytest tests scripts/schema_generation "$@"
python -m pyright --pythonpath "$test_environment/bin/python" \
    "$test_environment/lib/python3.12/site-packages/pysl1c3r" tests scripts/schema_generation

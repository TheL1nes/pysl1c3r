#!/usr/bin/env bash
set -euo pipefail
project_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_directory"
wheel_path="${1:?Usage: scripts/run_local_tests.sh path/to/pysl1c3r.whl [pytest arguments]}"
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
mkdir -p "$suite_directory/tests/test_data/raw_data/fdm_stls"
cp "$project_directory/src/tests/test_data/raw_data/fdm_stls/cap.stl" \
    "$project_directory/src/tests/test_data/raw_data/fdm_stls/75mm_frances (1).stl" \
    "$suite_directory/tests/test_data/raw_data/fdm_stls/"
tar -C "$project_directory/src" --exclude='native/occt-sources' -cf - native \
    | tar -C "$suite_directory/src" -xf -
cp -R "$project_directory/scripts/schema_generation" "$suite_directory/scripts/schema_generation"
mkdir -p "$suite_directory/scripts/windows"
cp "$project_directory/scripts/windows/python_versions.sh" "$suite_directory/scripts/windows/"
cp "$project_directory/scripts/native_artifacts.py" \
    "$project_directory/scripts/download_native_artifacts.py" \
    "$project_directory/scripts/pack_occt_sources.py" "$suite_directory/scripts/"
cp "$project_directory/pyproject.toml" "$project_directory/README.md" "$suite_directory/"
cd "$suite_directory"
export PYTHONPATH="$suite_directory"
export PATH="$test_environment/bin:$PATH"
python -m pytest tests scripts/schema_generation "$@"
site_packages="$("$test_environment/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
python -m pyright --warnings --pythonpath "$test_environment/bin/python" \
    "$site_packages/pysl1c3r" tests scripts/schema_generation

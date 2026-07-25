# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Python library for programmatic async control of 3D printing slicers. Wraps external AppImage binaries
(PrusaSlicer 2.9.4 FDM/SLA, OrcaSlicer 2.3.1 FDM) and exposes a unified async API.

## Common Commands

```bash
uv sync --all-groups        # Install all dependencies including dev
uv run pytest               # Run unit tests only (integration requires Docker + AppImage)
uv run pytest src/tests/unit/engines/test_orca_slicer_process_options.py  # Single test file
uv run pytest -k "test_name"  # Run by test name pattern
uv run ruff check .         # Lint
uv run ruff format .        # Format
uv run pyright              # Type check (strict)
uv run lint-imports --verbose  # Validate layered architecture
```

Integration tests require Docker with FUSE device (for AppImage extraction):
```bash
docker build . --file Dockerfile.test -t run_tests
docker run --device /dev/fuse --rm --security-opt apparmor:unconfined \
  --cap-add SYS_ADMIN run_tests bash -c "uv run pytest"
```

CI runs 8 duration-balanced `pytest-split` shards (see `.test_durations`), each as
its own kaniko build of `Dockerfile.ci`. That image builds on `slicer-engine-ci-base`
(`Dockerfile.ci-base`), which carries the slicer AppImages and sets
`SLICER_ENGINE_*_SLICER_PATH`; rebuild it via the manual `build-ci-base` job when a
slicer version changes. Tests and CI are Linux-only by design.

## Architecture

Strictly layered (enforced by import-linter; contracts defined in `.importlinter`):

```
engines → schemas → utils → core
```

**Layer responsibilities:**
- `core/` — Types (Literal profile names), exceptions, base Pydantic schemas, constants
- `schemas/` — Concrete Pydantic settings/result models for each slicer
- `utils/` — Slicer binary resolution (`resolve_slicer()`, `get_prusa_slicer()`, `get_orca_slicer()`)
- `engines/` — Slicer implementations (FDM and SLA variants)

### Slicer Binary Resolution

Binaries are **not** shipped in the wheel. `utils/slicer_resolver.resolve_slicer()`
walks: explicit `slicer_path=` → env var (`SLICER_ENGINE_*_SLICER_PATH`, then the
legacy bare name) → bundled `resources/bin` → user cache → `PATH` → per-OS install
locations → (Linux x86_64 only) download to the cache → `SlicerNotFoundError` with
a full search trace.

The per-OS data lives in one table, `SLICER_SPECS` in `core/consts/slicers.py`,
keyed by `(SlicerKindEnum, OSFamilyEnum)`. `UNSUPPORTED_SLICER_PLATFORMS` holds
combinations that are known-broken rather than merely absent (OrcaSlicer on
Windows). Adding or correcting an install location is a one-line change there.

`utils/slicer_discovery.py` takes `os_family`, `arch` and `env` as parameters
defaulting to the running system — that is what lets the Windows and macOS search
orders be unit-tested on Linux CI without `sys.platform` monkeypatching or skip
markers. Keep it that way when extending it.

`SlicerPlatformSpec` is a `NamedTuple`, not a Pydantic model, because
`core/schema/mixin.py` imports the partially-initialised `core` package — anything
in `core/consts/` importing `core/schema/` is a circular import at load time.

### Base Class Hierarchy

All slicers implement `ISlicerEngine` with three async operations:

```python
async def slice(*files, settings=None) -> SlicerResult
async def info(*files) -> list[BaseModelInfomation]
async def export_project(*files, output_file_path) -> FilePath
```

Each engine is composed of four internal components:
- **ModelInfo** — extracts metadata (volume, bounding box) from STL/3MF
- **ModelValidator** — validates files before slicing
- **Slicer** — core slicing (uses Template Method: `_before_slice()` then `_slice()`)
- **ProjectExporter** — exports to 3MF format

`BaseSlicer.slice()` is `@final`; extend `_before_slice()` or `_slice()` instead.

### Settings → CLI Args

`BaseSlicerSchema` (in `core/schema/mixin.py`) converts Pydantic models to CLI arguments via
`convert_to_cli_args()`. Only fields in `model_fields_set` (explicitly set) are serialized.
Field names use `_` → `-` conversion. OrcaSlicer overrides value serialization for multi-value
fields (comma-separated ints, semicolon-separated paths).

### OrcaSlicer ProcessOptions & FilamentOptions

`_BaseOrcaSlicerJsonOptions` (in `core/schema/orca_slicer.py`) is the shared base for both
`BaseOrcaSlicerProcessOptions` and `BaseOrcaSlicerFilamentOptions`. Both convert runtime
overrides to a dict for JSON merging. Only explicitly set fields are included. Values are
converted: `bool → "1"/"0"`, `int/float → str`.

**Process options** (11 categories) merge into the process JSON config via `_apply_process_overrides()`
in `engines/orca_slicer/slice_files.py`. Categories: Speed, Infill, LayersAndPerimeters, Support,
ExtrusionWidth, Acceleration, Retraction, SkirtBrimRaft, Ironing, Advanced, FuzzySkin.

**Filament options** (6 categories) merge into filament JSON configs via `_apply_filament_overrides()`.
Categories: CoolingFan, ExhaustFan, Temperature, FilamentFlow, FilamentRetraction, FilamentProperties.
Overrides are applied to all filament configs (single set, not per-filament).

### Pydantic Quirks

`BaseSliceSettings` and `BaseSlicerResult` have a `@model_validator(mode="before")` that
normalizes C++ serialized `"nil"`, `"none"`, `"None"` strings to Python `None`.

## Exception Hierarchy

All errors inherit from `BaseSlicerError` in `core/exceptions/common.py`, carrying:
`status_code`, `detail`, `slicer_steps`, `slicer_warnings`.

PrusaSlicer maps error comment strings to specific exception types via
`MAP_PRUSA_SLICER_ERROR` dict in `core/exceptions/prusa_slicer.py`.

## Test Patterns

Fixtures in `src/tests/conftest.py` follow a chained dependency pattern:
`slicer_settings → model_info → model_validator → slicer → project_exporter`.

Async tests use `@pytest.mark.asyncio` (asyncio_mode=auto in config, so not strictly required
in new tests). Test data (STL files) lives in `src/tests/test_data/raw_data/`.

Import structure within tests is layered: `integration → unit → fixtures → test_data`.

## Key Conventions

- Generics are used extensively — all base engine classes take TypeVars bound to Pydantic base models
- `BaseFDMSlicerEngine` and `BaseSLASlicerEngine` are tag interfaces (no additional methods)
- Literal types in `core/types/` define valid printer and filament profile names
- Resources (printer/filament configs) are bundled in `src/slicer_engine/resources/`
- Protected branches: `main`, `staging`, `development` (pre-commit hook enforced)

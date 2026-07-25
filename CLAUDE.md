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

CI shards the suite with pytest-split (8 parallel kaniko builds) using the committed
`.test_durations`; each shard runs inside the `Dockerfile.ci` build.

## Architecture

Strictly layered (enforced by import-linter; contracts defined in `.importlinter`):

```
engines → schemas → utils → core
```

**Layer responsibilities:**
- `core/` — Types (Literal profile names), exceptions, base Pydantic schemas, constants
- `schemas/` — Concrete Pydantic settings/result models for each slicer
- `utils/` — AppImage path discovery (`get_prusa_slicer()`, `get_orca_slicer()`)
- `engines/` — Slicer implementations (FDM and SLA variants)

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

### Configuration definitions (source of truth)

Both slicers' option names, types, ranges, enum values and defaults are
**generated from their C++ sources** by one tool with a dialect per slicer:

```bash
uv run python -m tools.slicer_config_def --slicer orca  --src ../OrcaSlicer
uv run python -m tools.slicer_config_def --slicer prusa --src ../PrusaSlicer
uv run python -m tools.slicer_config_def --slicer orca  --check   # CI gate
```

`--check` regenerates in memory and reports staleness without writing. The
generator formats its output with the repo's own `ruff` settings, so `--check`
compares like with like.

The committed registry carries only what the library loads back — types, bounds,
enum values, scopes, defaults, legacy renames, exit codes. Labels, tooltips,
categories, modes and source lines are consumed while generating the models,
where they end up in each field's `description`, so serialising them again would
be 55k lines of data nothing reads. It is written as one compact line for the
same reason: it is a build artifact, not something to review by eye — read it
through `get_orca_slicer_config()` / `get_prusa_slicer_config()`.

Where the two slicers differ, and why the dialect exists:

| | OrcaSlicer 2.3.1 | PrusaSlicer 2.9.4 |
|---|---|---|
| Enum declaration | `enum_values.push_back` | `set_enum<T>(...)`, five shapes |
| Config transport | JSON presets via `--load-settings` | `--option value` on argv |
| Model split | preset file (process/filament/machine) | printer technology (FFF/SLA) |
| Exit codes | negative `CLI_*`, observed as `256 + code` | plain 0/1, and `Print::validate` failures **exit 0** |
| Bound checking | inclusive with 1e-4 tolerance | strict; no `is_value_valid` |

A scalar boolean must be passed to PrusaSlicer as `--flag=0`, never `--flag 0`:
`CLI/Setup.cpp` only consumes a following token for non-boolean options, so the
separated form sets the flag *true* and leaves the value to be read as an input
file.

### OrcaSlicer configuration definition

OrcaSlicer option names, types, ranges, enum values and defaults are **generated from the
OrcaSlicer C++ sources**, not hand-written. This exists because OrcaSlicer reports none of
these mistakes at runtime: `PrintConfigDef::handle_legacy` ends with
`if (! print_config_def.has(opt_key)) opt_key = "";`, so an unknown or misspelled key is
dropped silently and the slice succeeds with default values.

```bash
uv run python -m tools.slicer_config_def --slicer orca --src ../OrcaSlicer
```

The tag **must** match the bundled AppImage (`resources/bin/OrcaSlicer-v2.3.1-x86_64.AppImage`);
upstream `main` is a different, incompatible version. Sources are read via `git show`, so no
build or checkout mutation is needed. The generator writes three artifacts:

| Artifact | Path |
|---|---|
| Registry (732 options, 44 enums, exit codes, legacy rules) | `resources/orca_config_def/<version>.json` |
| Shared option value types (45) | `core/types/orca_slicer/config_options.py` |
| Override models | `schemas/engines/orca_slicer/options/{process,filament,machine}_options.py` |
| Slice-result settings (561 options) | `schemas/engines/orca_slicer/options/slice_result_settings.py` |

The generator lives in `src/tools/slicer_config_def/` — inside the source tree so
`Dockerfile.ci`'s `COPY src` picks it up, but outside the wheel
(`packages = ["src/slicer_engine"]`).

`core/schema/orca_slicer_config.py` is the runtime view: `get_orca_slicer_config()` returns an
`OrcaSlicerConfigDefinition`, whose `OrcaSlicerOption`s carry `problems_with(value)` /
`serialize(value)`, and whose `exit_status(status)` decodes a process exit status.

### OrcaSlicer option overrides

One flat model per preset type, since a preset JSON is a flat key space and upstream's
`category` metadata is absent for a third of the options:

| Model | Options | Merged into | By |
|---|---|---|---|
| `OrcaSlicerProcessOptions` | 310 | process JSON | `override_preset()` |
| `OrcaSlicerFilamentOptions` | 99 | every filament JSON | `override_preset()` |
| `OrcaSlicerMachineOptions` | 127 | machine JSON | `override_preset()` |

Scope matters: retraction and Z-hop belong to `PrintConfigDef::extruder_option_keys`, i.e. the
**machine** preset. Writing them into the process JSON has no effect, so each model only
declares the keys of its own scope (verified by a test against `overridable_keys_of`).

`BaseOrcaSlicerPresetOptions` (in `core/schema/orca_slicer.py`) validates every set field
against the registry on construction, and `to_preset_overrides()` serialises the way a preset
JSON stores values: `bool → "1"/"0"`, percentages keep their `%`, per-extruder options become
lists of strings, points become `"XxY"`. `to_dict()` returns the raw Python values.

### Slice results

`OrcaSlicerSliceResultSettings` is the same option set read the other way round — out of the
G-code `CONFIG_BLOCK` — so it is generated from the same registry. Values arrive as
C++-serialised strings, which is what the `BeforeValidator` types in `core/utils/strings.py`
are for: `StringNoneType` (`"nil"` → `None`), `FloatListType` (comma-joined per-extruder
values), `ProcentType` (strips `%`), `FloatTupleType` (`"XxY"`), `ColorType`. Every field is
optional, so one renamed comment cannot fail a slice that already produced G-code.

### Pydantic Quirks

`BaseSliceSettings` and `BaseSlicerResult` have a `@model_validator(mode="before")` that
normalizes C++ serialized `"nil"`, `"none"`, `"None"` strings to Python `None`.

## Exception Hierarchy

All errors inherit from `BaseSlicerError` in `core/exceptions/common.py`, carrying:
`status_code`, `detail`, `slicer_steps`, `slicer_warnings`.

PrusaSlicer maps error comment strings to specific exception types via
`MAP_PRUSA_SLICER_ERROR` dict in `core/exceptions/prusa_slicer.py`. OrcaSlicer has its own
`MAP_ORCA_SLICER_ERROR`, whose `comment` strings are copied verbatim from `Print::validate`
at the pinned tag.

Config problems detected *before* the binary runs raise `OrcaSlicerConfigError` subclasses:
`UnknownOrcaOptionError`, `OrcaSlicerOptionScopeError`, `InvalidOrcaOptionValueError`.

**Exit codes:** OrcaSlicer's `main()` returns the negative `CLI_*` constants from
`libslic3r/Utils.hpp`, but a process status only carries its low byte, so callers observe
`256 + code` — 156 is `CLI_SLICING_ERROR` (-100), not a warning. Use
`get_orca_slicer_config().exit_status(status)` rather than comparing raw statuses.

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

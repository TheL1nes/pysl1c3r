# slicer_config_def

Extracts a slicer's configuration definition (`PrintConfigDef`) from its
upstream C++ sources and emits a machine-readable JSON registry that the Python
library uses as its single source of truth for option names, types, ranges,
enum values and defaults.

This replaces empirically guessing option behaviour by generating `.gcode`.

## Why a static parser and not a C++ dump

Neither slicer has a `--dump-config-def` action: `--help-fff` is commented out in
`CLIActionsConfigDef`, `print_cli_help` emits no types/ranges, and nothing in the
tree serialises `PrintConfigDef::options`. Building the C++ to add one costs
hours of dependency builds per version bump. `PrintConfig.cpp` is instead highly
regular (`def = this->add("key", coType); def->field = ...;`), so a scanner
reaches full coverage cheaply and works against any tag via `git show`.

## Usage

```bash
uv run python -m tools.slicer_config_def --slicer orca --src ../OrcaSlicer
uv run python -m tools.slicer_config_def --slicer orca --check
```

`--check` regenerates in memory and reports which committed files are stale; it
writes nothing, so it is safe to run in CI.

The tag **must** match the bundled AppImage
(`src/slicer_engine/resources/bin/OrcaSlicer-<tag>-x86_64.AppImage`); the
upstream `main` branch is a different, incompatible version.

Sources are read with `git show <tag>:<path>`, so no checkout/worktree is
mutated and no build is required.

## Outputs

`<out>/<version>.json` — the registry. See `registry.py` for the schema.

# orca_config_def

Extracts the OrcaSlicer configuration definition (`PrintConfigDef`) from the
upstream C++ sources and emits a machine-readable JSON registry that the Python
library uses as its single source of truth for option names, types, ranges,
enum values and defaults.

This replaces empirically guessing option behaviour by generating `.gcode`.

## Why a static parser and not a C++ dump

OrcaSlicer has no `--dump-config-def` action: `--help-fff` is commented out in
`CLIActionsConfigDef`, `print_cli_help` emits no types/ranges, and nothing in the
tree serialises `PrintConfigDef::options`. Building the C++ to add one costs
hours of dependency builds per version bump. `PrintConfig.cpp` is instead highly
regular (`def = this->add("key", coType); def->field = ...;`), so a scanner
reaches full coverage cheaply and works against any tag via `git show`.

## Usage

```bash
uv run python -m tools.orca_config_def \
    --orca-src ../OrcaSlicer \
    --tag v2.3.1 \
    --out src/slicer_engine/resources/orca_config_def
```

The tag **must** match the bundled AppImage
(`src/slicer_engine/resources/bin/OrcaSlicer-<tag>-x86_64.AppImage`); the
upstream `main` branch is a different, incompatible version.

Sources are read with `git show <tag>:<path>`, so no checkout/worktree is
mutated and no build is required.

## Outputs

`<out>/<version>.json` — the registry. See `registry.py` for the schema.

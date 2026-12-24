# Proposal

## Why

`uv tool run pysl1c3r` cannot run because the distribution has no executable. Users need one consistent command-line interface for all supported slicers.

## What Changes

- Add a `pysl1c3r` executable implemented with Typer for version 1.1.0.
- Expose existing slicer operations under `slicer <backend>` and utilities under `tool`, including backend-specific capabilities where supported.
- Add `Slicer` with explicit printer or technology selection and a typed common settings model for `slicer auto`.
- Expose 3MF inspection, preview extraction, normalization and painting, G-code previews and project creation.
- Render model thumbnails with material colors from 3MF.
- Reuse the same Pydantic settings and result models for the Python API and CLI, with a common settings model for automatic selection.
- Document executable usage, settings, errors, and examples.

## Capabilities

### New Capabilities

- `slicer-cli`: Common command-line access to supported slicer operations using existing Python API models.

### Modified Capabilities

None.

## Impact

Package entry point, Typer dependency, CLI adapter, tests, and documentation. Existing backend Python APIs remain unchanged; `Slicer` adds an automatic selection entry point.

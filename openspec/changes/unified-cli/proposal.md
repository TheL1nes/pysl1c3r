# Proposal

## Why

`uv tool run pysl1c3r` cannot run because the distribution has no executable. Users need one consistent command-line interface for all supported slicers.

## What Changes

- Add a `pysl1c3r` executable implemented with Typer for version 1.1.0.
- Expose the existing slicer operations through one consistent interface, including backend-specific capabilities where supported.
- Validate configuration and serialize results using the same Pydantic models as the Python API, without parallel CLI schemas.
- Document executable usage, settings, errors, and examples.

## Capabilities

### New Capabilities

- `slicer-cli`: Common command-line access to supported slicer operations using existing Python API models.

### Modified Capabilities

None.

## Impact

Package entry point, Typer dependency, CLI adapter, tests, and documentation. Existing Python APIs remain unchanged.

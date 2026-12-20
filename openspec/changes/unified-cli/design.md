# Design

## Context

The package exposes synchronous wrappers for Prusa FDM, Prusa SLA, Orca and Dragonfruit. Their operations and settings differ. The package has no console entry point; see the proposal and slicer-cli spec.

## Goals / Non-Goals

- Make the Python library's supported operations accessible through a consistent CLI without changing its public contracts.
- Preserve distinct backend capabilities and typed settings.
- Do not wrap the upstream slicer executables or introduce another slicer implementation.

## Decisions

- Register `pysl1c3r` as a console script and use Typer for command discovery and argument handling. A separate executable per backend would fragment the interface.
- Use the existing Python wrappers and their exact Pydantic settings and result models. CLI configuration is transport input validated by the relevant existing model, not a second schema or a hand-maintained copy of fields. JSON settings input allows nested models and fields to remain faithful to the Python API; command help identifies the expected model and how to inspect its JSON schema.
- Group operations consistently by selected backend, while exposing additional operations only where the backend supports them. Do not invent unsupported operations to make the groups identical.
- Provide JSON for machine-readable model results, explicit paths for file outputs, errors on stderr and nonzero exit codes. Preserve underlying error detail without a generic success fallback.
- Verify the installed console entry point and `uv tool run` path in addition to command tests. Test with actual backends and existing fixtures where relevant.

## Risks / Trade-offs

- [Different backend capabilities and settings] → Test each backend and document operation availability.
- [Schema drift] → Reuse the actual Pydantic classes and verify the CLI and Python API accept the same settings.
- [Large settings models] → Accept structured JSON and expose schema/help instead of duplicating every option in a separate CLI model.

## Migration Plan

Add the Typer dependency and console entry point for 1.1.0; existing Python callers require no migration. Rollback removes the entry point and CLI adapter without changing stored data or Python API contracts.

# Design

## Context

The package exposes synchronous wrappers for Prusa FDM, Prusa SLA, Orca and Dragonfruit. Their operations and settings differ. The package has no console entry point; see the proposal and slicer-cli spec.

## Goals / Non-Goals

- Make the Python library's supported operations accessible through `pysl1c3r tool <action>` and `pysl1c3r slicer <backend> <action>`, preserving existing backend APIs.
- Preserve distinct backend capabilities and typed settings.
- Do not wrap the upstream slicer executables or introduce another slicer implementation.

## Decisions

- Register `pysl1c3r` as a console script and use Typer for command discovery and argument handling. A separate executable per backend would fragment the interface.
- Use existing Python wrappers and their exact Pydantic settings and result models for explicit backends. Expose their options in CLI help and validate with the same model. Add one explicit common settings model for `Slicer` and `slicer auto`.
- Select the automatic backend using the explicitly supplied printer or the printer recorded in a 3MF project, its available profiles and the project's requirements. Use project origin to distinguish compatible backends where applicable. Report missing, unknown or conflicting input; never infer a printer or technology from mesh file extension. Validate printer, process and material compatibility before estimates and slicing.
- Preserve print settings stored in a 3MF project by default; explicitly supplied common settings override them. Reject a conflict between an explicitly selected printer and the printer recorded in the project.
- Group operations consistently by selected backend, while exposing additional operations only where the backend supports them. Do not invent unsupported operations to make the groups identical.
- Extend the existing model renderer to preserve material colors from 3MF, with tests for painted regions and actual color output.
- Provide JSON for machine-readable model results, explicit paths for file outputs, errors on stderr and nonzero exit codes. Preserve underlying error detail without a generic success fallback.
- Verify the installed console entry point and `uv tool run` path in addition to command tests. Test with actual backends and existing fixtures where relevant.

## Risks / Trade-offs

- [Different backend capabilities and settings] → Test each backend and document operation availability.
- [Schema drift] → Reuse the actual Pydantic classes and verify the CLI and Python API accept the same settings.
- [Large settings models] → Reuse the existing model contracts and expose backend-specific options without parallel settings models.

## Migration Plan

Add the Typer dependency and console entry point for 1.1.0; existing Python callers require no migration. Rollback removes the entry point and CLI adapter without changing stored data or Python API contracts.
